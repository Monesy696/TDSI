#!/usr/bin/env python3
"""Run EXP-002-0 public reproduction and EXP-002-A DEVELOPMENT, never confirmation."""
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import resource
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "src"))
from exp002 import oracle, tasks
from exp002.engine import Agent, ARMS

def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

def reproduce(out):
    target = out / "public-pilot"
    target.mkdir()
    tests = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT / "core", capture_output=True, text=True)
    (out / "public-unit-tests.stdout.txt").write_text(tests.stdout, encoding="utf-8")
    (out / "public-unit-tests.stderr.txt").write_text(tests.stderr, encoding="utf-8")
    if tests.returncode:
        raise RuntimeError("Original Core tests failed")
    command = [sys.executable, "-B", "-m", "tdsi.experiment", "--seeds", "20", "--budget", "1800", "--probe-budget", "650", "--out", str(target)]
    result = subprocess.run(command, cwd=ROOT / "core", capture_output=True, text=True)
    (target / "stdout.json").write_text(result.stdout, encoding="utf-8")
    (target / "stderr.txt").write_text(result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError("Public pilot reproduction failed")
    names = ["tasks.csv", "checkpoints.csv", "summary.csv", "paired_D_C.csv", "events.jsonl", "states.json", "config.json", "stdout.json"]
    comparisons = []
    for name in names:
        expected = ROOT / "core" / "results" / "pilot" / name
        actual = target / name
        match = actual.read_bytes() == expected.read_bytes()
        comparisons.append({"file": name, "byte_identical": match, "sha256": hashlib.sha256(actual.read_bytes()).hexdigest()})
    write_json(out / "public-reproduction.json", {"source": git("rev-parse", "HEAD"), "command": command, "tests_returncode": tests.returncode, "comparisons": comparisons, "timing_compared": False})
    if not all(item["byte_identical"] for item in comparisons):
        raise RuntimeError("Public reproduction differs; inspect saved files")

def evaluate(state, pool, seed, drift, budget):
    before = json.dumps(state, sort_keys=True)
    records = []
    for index, task in enumerate(pool):
        train, validation = tasks.examples(task, seed * 10000 + index + 5000)
        a = Agent.restore(state, probe_budget=budget)
        candidate, status = a.solve(task["kind"], train, validation, drift, learn=False)
        # The independent backend checks the entire finite domain, including seen inputs.
        exact, oracle_cost = oracle.exact(candidate, task["inputs"], task["outputs"], task["kind"], drift)
        records.append({
            "task_id": task["id"], "family": task["family"], "kind": task["kind"],
            "solved": int(exact), "status": status, "candidate": list(candidate or ()),
            "solver_work": a.meter.used, "oracle_atomic_work": oracle_cost,
            "solver_costs": dict(a.meter.counts),
        })
    if before != json.dumps(state, sort_keys=True):
        raise RuntimeError("Evaluation mutated learning state")
    return records

def develop(out, registration):
    generation_start = time.process_time()
    discovery, transfer = tasks.catalog()
    retention = [v for kind in tasks.PRIMITIVES for v in [t for t in discovery if t["kind"] == kind][:8]]
    pool = retention + transfer
    assert len({v["id"] for v in pool}) == len(pool)
    task_generation_cpu = time.process_time() - generation_start
    write_json(out / "development-tasks.json", {"identity": "public development; NOT confirmation", "discovery": discovery, "transfer": transfer})
    rows, checkpoints, paired, events = [], [], [], []
    aggregate, initial, finals = {}, {}, {}
    for seed in registration["development_seeds"]:
        schedule = tasks.schedule(discovery, seed, registration["batches"])
        # Balanced deterministic arm order; all arms receive the same task stream.
        order = list(ARMS)
        random.Random(seed + 20000).shuffle(order)
        for arm in order:
            start_cpu, start_wall = time.process_time(), time.perf_counter()
            agent = Agent(arm, registration["cumulative_logical_budget"], registration["per_task_budget"], registration["max_expanded_primitive_depth"], registration["max_library_nodes"])
            def checkpoint(batch):
                state = agent.checkpoint()
                scores = evaluate(state, pool, seed, batch > 50, registration["per_probe_budget"])
                solved = {v["task_id"] for v in scores if v["solved"]}
                if batch == 0:
                    initial[(seed, arm)] = solved
                previous = initial[(seed, arm)]
                transfer_ids = {v["id"] for v in transfer}
                checkpoints.append({
                    "seed": seed, "arm": arm, "batch": batch, "drift": batch > 50,
                    "learning_work": agent.meter.used, "gained": len(solved - previous),
                    "lost": len(previous - solved), "net": len(solved) - len(previous),
                    "coverage": len(solved) / len(pool),
                    "transfer_coverage": len(solved & transfer_ids) / len(transfer_ids),
                    "solver_work": sum(v["solver_work"] for v in scores),
                    "oracle_atomic_work": sum(v["oracle_atomic_work"] for v in scores),
                })
                write_json(out / "checkpoints" / (str(seed) + "-" + arm + "-" + str(batch) + ".json"), {"state": state, "scores": scores})
                finals[(seed, arm)] = solved
            checkpoint(0)
            for batch, task in enumerate(schedule, 1):
                before = Counter(agent.meter.counts)
                train, validation = tasks.examples(task, seed * 10000 + batch)
                candidate, status = agent.solve(task["kind"], train, validation, batch > 50)
                exact, oracle_cost = oracle.exact(candidate, task["inputs"], task["outputs"], task["kind"], batch > 50)
                costs = agent.meter.counts - before
                rows.append({
                    "seed": seed, "arm": arm, "batch": batch, "task_id": task["id"],
                    "kind": task["kind"], "drift": int(batch > 50), "solved": int(exact),
                    "status": status, "work": sum(costs.values()), "cumulative_work": agent.meter.used,
                    "oracle_atomic_work": oracle_cost, "nodes": len(agent.nodes),
                    "solution": json.dumps(candidate), "costs": json.dumps(dict(costs), sort_keys=True),
                })
                if batch in (25, 50, 100):
                    checkpoint(batch)
            elapsed_cpu, elapsed_wall = time.process_time() - start_cpu, time.perf_counter() - start_wall
            aggregate[(seed, arm)] = {
                "seed": seed, "arm": arm, "solved": sum(v["solved"] for v in rows if v["seed"] == seed and v["arm"] == arm),
                "actual_learning_work": agent.meter.used,
                "cpu_seconds_including_probes": elapsed_cpu, "wall_seconds_including_probes": elapsed_wall,
                "process_rss_high_water_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                "costs": json.dumps(dict(agent.meter.counts), sort_keys=True),
            }
            events.extend({"seed": seed, "arm": arm, **e} for e in agent.events)
        d = next(v for v in checkpoints if v["seed"] == seed and v["arm"] == "dynamic" and v["batch"] == 100)
        b = next(v for v in checkpoints if v["seed"] == seed and v["arm"] == "cache" and v["batch"] == 100)
        paired.append({
            "seed": seed, "dynamic_minus_cache_net": d["net"] - b["net"],
            "dynamic_minus_cache_transfer_coverage": d["transfer_coverage"] - b["transfer_coverage"],
            "dynamic_minus_cache_work": aggregate[(seed, "dynamic")]["actual_learning_work"] - aggregate[(seed, "cache")]["actual_learning_work"],
        })
    write_csv(out / "tasks.csv", rows)
    write_csv(out / "checkpoints.csv", checkpoints)
    write_csv(out / "runs.csv", list(aggregate.values()))
    write_csv(out / "paired_dynamic_cache.csv", paired)
    (out / "events.jsonl").write_text("".join(json.dumps(v, sort_keys=True) + "\n" for v in events), encoding="utf-8")
    final_summary = []
    for arm in ARMS:
        cs = [v for v in checkpoints if v["arm"] == arm and v["batch"] == 100]
        ar = [v for v in aggregate.values() if v["arm"] == arm]
        n = len(cs)
        final_summary.append({
            "arm": arm, "seeds": n,
            "learning_solved": sum(v["solved"] for v in ar),
            "mean_learning_work": sum(v["actual_learning_work"] for v in ar) / n,
            "mean_net": sum(v["net"] for v in cs) / n,
            "mean_final_transfer_coverage": sum(v["transfer_coverage"] for v in cs) / n,
            "mean_cpu_seconds_including_probes": sum(v["cpu_seconds_including_probes"] for v in ar) / n,
        })
    write_csv(out / "summary.csv", final_summary)
    # Budget and accounting checks are independent of success direction.
    assert len(rows) == len(ARMS) * len(registration["development_seeds"]) * 100
    assert all(v["actual_learning_work"] <= registration["cumulative_logical_budget"] for v in aggregate.values())
    assert all(sum(json.loads(v["costs"]).values()) == v["actual_learning_work"] for v in aggregate.values())
    summary = {
        "status": "development_completed", "confirmatory": False,
        "learning_rows": len(rows), "checkpoint_count": len(checkpoints),
        "task_generation_cpu_seconds": task_generation_cpu,
        "discovery_semantic_functions": len(discovery), "transfer_semantic_functions": len(transfer),
        "semantic_split_disjoint": True, "max_expanded_depth_all_arms": 5,
        "arms": final_summary, "paired": paired,
        "limitations": registration["limitations"],
    }
    write_json(out / "summary.json", summary)
    return summary

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Output must not exist")
    if args.source_commit != git("rev-parse", "HEAD"):
        parser.error("source commit differs from actual HEAD")
    out = args.out.resolve()
    out.mkdir(parents=True)
    (out / "checkpoints").mkdir()
    registration = json.loads((HERE / "DEVELOPMENT-REGISTRATION.json").read_text())
    write_json(out / "run-manifest.json", {
        "experiment": "EXP-002-0 and EXP-002-A / EXP-001-R1 DEVELOPMENT",
        "source_commit": args.source_commit, "branch": git("branch", "--show-current"),
        "working_tree_at_start": git("status", "--porcelain=v1"),
        "runtime": {"python": sys.version, "platform": platform.platform(), "cpu": platform.processor(), "cpu_count": os.cpu_count()},
        "registration": registration,
        "code_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__), *sorted((HERE / "src" / "exp002").glob("*.py"))]},
        "confirmation_opened": False,
    })
    try:
        reproduce(out)
        summary = develop(out, registration)
        print(json.dumps(summary, sort_keys=True))
    except Exception as exc:
        write_json(out / "FAILURE.json", {"type": type(exc).__name__, "message": str(exc), "source_commit": args.source_commit})
        raise

if __name__ == "__main__":
    main()
