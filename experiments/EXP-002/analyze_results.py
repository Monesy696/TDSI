#!/usr/bin/env python3
"""Verify preserved EXP-002 development data without rerunning or changing it."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)

def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))

def check(root, result):
    analysis = result.parents[1] / "analysis"
    hashes = json.loads((analysis / "archive-file-hashes.json").read_text())
    for record in hashes:
        path = result / record["path"]
        require(path.is_file(), "missing original artifact: " + record["path"])
        data = path.read_bytes()
        require(len(data) == record["bytes"] and hashlib.sha256(data).hexdigest() == record["sha256"], "original artifact digest mismatch: " + record["path"])
    rows = read_csv(result / "tasks.csv")
    runs = read_csv(result / "runs.csv")
    checks = read_csv(result / "checkpoints.csv")
    summary = json.loads((result / "summary.json").read_text())
    manifest = json.loads((result / "run-manifest.json").read_text())
    require(len(rows) == 6000 and len(runs) == 60 and len(checks) == 240, "record count mismatch")
    require(len({(r["seed"], r["arm"], r["batch"]) for r in rows}) == 6000, "duplicate task key")
    for path, expected in manifest["code_sha256"].items():
        require(hashlib.sha256((root / path).read_bytes()).hexdigest() == expected, "current source differs from executed source: " + path)
    for row in rows:
        require(sum(json.loads(row["costs"]).values()) == int(row["work"]), "task cost mismatch")
        require(int(row["work"]) <= 5000 and int(row["cumulative_work"]) <= 150000, "budget cap violation")
    arms = [r["arm"] for r in summary["arms"]]
    for seed in map(str, range(1000, 1010)):
        streams = []
        for arm in arms:
            stream = sorted((r for r in rows if r["seed"] == seed and r["arm"] == arm), key=lambda r: int(r["batch"]))
            require(len(stream) == 100, "missing paired task stream")
            streams.append([(r["batch"], r["task_id"], r["kind"], r["drift"]) for r in stream])
        require(all(s == streams[0] for s in streams), "unpaired task schedules")
    for run in runs:
        subset = [r for r in rows if r["seed"] == run["seed"] and r["arm"] == run["arm"]]
        counters = json.loads(run["costs"])
        total = int(run["actual_learning_work"])
        require(sum(counters.values()) == total, "run counter mismatch")
        require(sum(int(r["work"]) for r in subset) + counters.get("checkpoint_64bytes", 0) == total, "persistence cost omitted")
        final = [r for r in checks if r["seed"] == run["seed"] and r["arm"] == run["arm"] and r["batch"] == "100"]
        require(len(final) == 1 and int(final[0]["learning_work"]) == total, "final checkpoint mismatch")
        require(sum(int(r["solved"]) for r in subset) == int(run["solved"]), "run success count mismatch")
    failures = {}
    for s in summary["arms"]:
        arm = s["arm"]
        ar = [r for r in rows if r["arm"] == arm]
        rr = [r for r in runs if r["arm"] == arm]
        cc = [r for r in checks if r["arm"] == arm and r["batch"] == "100"]
        require(sum(int(r["solved"]) for r in ar) == s["learning_solved"], "summary success mismatch")
        require(abs(sum(int(r["actual_learning_work"]) for r in rr) / 10 - s["mean_learning_work"]) < 1e-8, "summary cost mismatch")
        require(abs(sum(float(r["transfer_coverage"]) for r in cc) / 10 - s["mean_final_transfer_coverage"]) < 1e-10, "summary transfer mismatch")
        failures[arm] = dict(Counter(r["status"] for r in ar if r["solved"] == "0"))
    return {
        "status": "passed", "evidence_type": "artifact_and_raw_accounting_validation",
        "executed_source_commit": manifest["source_commit"],
        "artifact_files_verified": len(hashes), "learning_rows": len(rows),
        "seed_arm_runs": len(runs), "checkpoints": len(checks),
        "task_streams_paired": True, "task_and_checkpoint_costs_reconciled": True,
        "failures_preserved": failures, "confirmation_executed": False,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    print(json.dumps(check(root, args.result.resolve()), sort_keys=True))

if __name__ == "__main__":
    main()
