"""Auditable paired experiment harness; all test labels stay outside learner."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import platform
import random
import statistics
import subprocess
import time

from .controller import Controller, GROUPS, PartialValidation
from .dsl import Budget, BudgetExceeded, ExecutionError, execute
from .memory import load_checkpoint, save_checkpoint
from .world import BASE, Task, probe_tasks, task_stream


def calibration_callback(pairs):
    """Only calibration labels are in this closure; no final test reference."""
    immutable_pairs = tuple(pairs)

    def validate(program, graph, budget, inc_step):
        evidence = []
        try:
            for x, expected in immutable_pairs:
                budget.charge(2)  # comparison and evidence bookkeeping
                try:
                    actual = execute(program, x, graph, inc_step, budget)
                    ok = actual == expected
                except ExecutionError:
                    ok = False
                evidence.append((x, expected, ok))
        except BudgetExceeded as exc:
            raise PartialValidation(evidence) from exc
        return evidence
    return validate


def test_program(program, graph, pairs, inc_step):
    budget = Budget(10**7)
    if program is None:
        return {"accuracy": 0.0, "passed": False, "work": 0}
    correct = 0
    for x, expected in pairs:
        budget.charge()
        try:
            correct += execute(program, x, graph, inc_step, budget) == expected
        except ExecutionError:
            pass
    return {"accuracy": correct / len(pairs), "passed": correct == len(pairs),
            "work": budget.spent}


def evaluate_probes(controller: Controller, seed: int) -> dict:
    """Read-only tests: no validation callback, no trust updates or cached answers."""
    before = json.dumps(controller.to_dict(), sort_keys=True)
    success, work = [], 0
    for task in probe_tasks(seed):
        budget = Budget(controller.config["probe_budget_per_task"])
        try:
            program = controller.predict_program(task.task_id, task.demonstrations, budget)
        except BudgetExceeded:
            program = None
        result = test_program(program, controller.graph, task.test, controller.inc_step)
        success.append(int(result["passed"]))
        work += budget.spent + result["work"]
    if json.dumps(controller.to_dict(), sort_keys=True) != before:
        raise AssertionError("Evaluation mutated learner state")
    return {"coverage": statistics.mean(success),
            "base_coverage": statistics.mean(success[:len(BASE)]),
            "transfer_coverage": statistics.mean(success[len(BASE):]),
            "work": work, "passed_by_task": success}


def unique_behaviors(controller: Controller):
    """Finite observational deduplication, not proof of semantic equivalence."""
    signatures = set()
    probe_x = (-7, -2, 0, 3, 8)
    budget = Budget(10**7)
    for node_id, node in controller.graph.nodes.items():
        budget.charge()
        if node.status != "trusted":
            continue
        try:
            signatures.add(tuple(execute((node_id,), x, controller.graph,
                                         controller.inc_step, budget) for x in probe_x))
        except ExecutionError:
            pass
    return len(signatures), budget.spent


def run_one(config: dict, seed: int, group: str, output: Path,
            resume_state: dict | None = None, stop_after: int | None = None) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    controller = Controller.from_dict(resume_state["controller"]) if resume_state else Controller(group, config)
    rows = list(resume_state.get("rows", [])) if resume_state else []
    snapshots = list(resume_state.get("snapshots", [])) if resume_state else []
    tasks = task_stream(seed, config["repeats"])
    cursor = int(resume_state["next_index"]) if resume_state else 0
    start_time = time.perf_counter()
    if not snapshots:
        initial = evaluate_probes(controller, seed)
        snapshots.append({"phase": "initial", "round": 0, **initial})
    end = min(len(tasks), stop_after) if stop_after is not None else len(tasks)
    for index in range(cursor, end):
        task = tasks[index]
        change = controller.notify_change(2 if task.phase == "changed" else 1)
        result = controller.fit(task.task_id, task.demonstrations,
                                calibration_callback(task.calibration), index)
        tested = test_program(result.program, controller.graph, task.test, controller.inc_step)
        # Important: tested is only recorded, never returned to controller.fit.
        row = {"seed": seed, "group": group, "round": index, "phase": task.phase,
               "task_id": task.task_id, "success": int(tested["passed"]),
               "test_accuracy": tested["accuracy"],
               "search_work": result.costs.get("search", 0),
               "calibration_work": result.costs.get("calibration", 0),
               "management_work": result.costs.get("management", 0) + change["management"],
               "test_work": tested["work"], "candidates": result.candidates,
               "direct_reuse": int(result.direct_reuse),
               "counterexamples": result.counterexamples, "budget_exhausted": int(result.exhausted),
               "invalidated_by_change": change["invalidated"],
               "nodes": len(controller.graph),
               "trusted_nodes": sum(n.status == "trusted" for n in controller.graph.nodes.values()),
               "latent_tasks": len(controller.latent),
               "max_abstraction_depth": max((n.depth for n in controller.graph.nodes.values()), default=0),
               "program": list(result.program) if result.program is not None else None}
        rows.append(row)
        if index == len(tasks) - 1 or tasks[index + 1].phase != task.phase:
            snapshots.append({"phase": task.phase, "round": index + 1,
                              **evaluate_probes(controller, seed)})
    semantic_count, semantic_work = unique_behaviors(controller)
    complete = end == len(tasks)
    elapsed = time.perf_counter() - start_time
    checkpoint = {"schema_version": 1, "experiment": "EXP-001", "config": config,
                  "seed": seed, "group": group, "next_index": end,
                  "controller": controller.to_dict(), "rows": rows,
                  "snapshots": snapshots, "complete": complete}
    checkpoint = json.loads(json.dumps(checkpoint))
    checkpoint_path = output / f"{group}_seed_{seed:03d}.checkpoint.json"
    save_checkpoint(checkpoint_path, checkpoint)
    # A real round trip, not merely a successful write.
    restored = load_checkpoint(checkpoint_path)
    if restored != checkpoint:
        raise AssertionError("Checkpoint did not preserve experiment state")
    phase_success = {phase: statistics.mean(r["success"] for r in rows if r["phase"] == phase)
                     for phase in sorted({r["phase"] for r in rows})}
    final_probe = snapshots[-1]
    learning_work = sum(r["search_work"] + r["calibration_work"] + r["management_work"] for r in rows)
    evaluation_work = sum(r["test_work"] for r in rows) + sum(s["work"] for s in snapshots) + semantic_work
    summary = {"seed": seed, "group": group, "complete": complete, "tasks": len(rows),
               "task_success": statistics.mean(r["success"] for r in rows) if rows else 0,
               "phase_success": phase_success,
               "learning_work": learning_work, "evaluation_work": evaluation_work,
               "total_work": learning_work + evaluation_work,
               "calibration_work": sum(r["calibration_work"] for r in rows),
               "management_work": sum(r["management_work"] for r in rows),
               "candidates": sum(r["candidates"] for r in rows),
               "final_probe_coverage": final_probe["coverage"],
               "final_base_coverage": final_probe["base_coverage"],
               "final_transfer_coverage": final_probe["transfer_coverage"],
               "direct_reuse": sum(r["direct_reuse"] for r in rows),
               "trusted_nodes": sum(n.status == "trusted" for n in controller.graph.nodes.values()),
               "distinct_probe_behaviors": semantic_count,
               "max_depth": max((n.depth for n in controller.graph.nodes.values()), default=0),
               "latent_tasks": len(controller.latent),
               "counterexamples": sum(r["counterexamples"] for r in rows),
               "invalidated_by_change": sum(r["invalidated_by_change"] for r in rows),
               "wall_seconds": elapsed, "checkpoint_bytes": checkpoint_path.stat().st_size,
               "checkpoint_io_operations": 2,
               "checkpoint_file": checkpoint_path.name}
    (output / f"{group}_seed_{seed:03d}.json").write_text(
        json.dumps({"summary": summary, "snapshots": snapshots, "rows": rows}, indent=2), encoding="utf-8")
    return {"summary": summary, "snapshots": snapshots, "rows": rows}


def bootstrap_mean_interval(values: list[float], seed: int = 20261129, samples: int = 4000):
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(values, k=len(values))) for _ in range(samples))
    return [means[int(samples * .025)], means[int(samples * .975)]]


def aggregate(runs: list[dict]) -> dict:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for run in runs:
        grouped[run["summary"]["group"]].append(run["summary"])
    metrics = ["task_success", "learning_work", "evaluation_work", "total_work",
               "calibration_work", "management_work", "final_probe_coverage",
               "final_base_coverage", "final_transfer_coverage", "direct_reuse",
               "trusted_nodes", "distinct_probe_behaviors", "max_depth",
               "latent_tasks", "invalidated_by_change", "wall_seconds", "checkpoint_bytes"]
    out = {"groups": {}, "paired_tdsi_minus_confidence": {},
           "interpretation": "Finite synthetic DSL pilot; not general self-growth evidence."}
    for group, summaries in grouped.items():
        record = {"n_seeds": len(summaries)}
        for metric in metrics:
            values = [s[metric] for s in summaries]
            record[metric] = {"mean": statistics.mean(values),
                              "sd": statistics.stdev(values) if len(values) > 1 else 0}
        record["phase_success"] = {
            p: statistics.mean(s["phase_success"][p] for s in summaries)
            for p in summaries[0]["phase_success"]}
        out["groups"][group] = record
    if "tdsi" in grouped and "confidence" in grouped:
        tdsi = {s["seed"]: s for s in grouped["tdsi"]}
        baseline = {s["seed"]: s for s in grouped["confidence"]}
        common = sorted(set(tdsi) & set(baseline))
        for metric in ("task_success", "total_work", "learning_work", "final_probe_coverage"):
            diffs = [tdsi[s][metric] - baseline[s][metric] for s in common]
            out["paired_tdsi_minus_confidence"][metric] = {
                "n_pairs": len(diffs), "mean_difference": statistics.mean(diffs),
                "bootstrap_95_interval": bootstrap_mean_interval(diffs)}
    return out


def run_experiment(config: dict, output: Path, progress=print) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    config_text = json.dumps(config, sort_keys=True, indent=2)
    (output / "config.json").write_text(config_text, encoding="utf-8")
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True).strip())
    except (OSError, subprocess.CalledProcessError):
        commit = None
        dirty = None
    source_root = Path(__file__).parent
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source_root.glob("*.py"))}
    manifest = {"experiment": "EXP-001", "python": platform.python_version(),
                "platform": platform.platform(), "git_commit": commit, "git_dirty": dirty,
                "config_sha256": hashlib.sha256(config_text.encode()).hexdigest(),
                "source_sha256": source_hashes,
                "started_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "evaluator_feedback": "final tests never update learner",
                "cost_unit": "synthetic operations, not FLOPs; I/O bytes separately"}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    runs = []
    for seed in config["seeds"]:
        for group in config["groups"]:
            run = run_one(config, seed, group, output)
            runs.append(run)
            s = run["summary"]
            progress(f"seed={seed:02d} group={group:10s} success={s['task_success']:.3f} work={s['total_work']} probe={s['final_probe_coverage']:.3f}")
    summary = aggregate(runs)
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    rows = [row for run in runs for row in run["rows"]]
    with (output / "rounds.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "program": json.dumps(row["program"])})
    return summary
