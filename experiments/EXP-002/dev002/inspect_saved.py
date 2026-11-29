"""Post-run checks and descriptive diagnostics over the original DEV-002 record."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def inspect(directory):
    for path,digest in load(directory/"hashes.json").items():
        if hashlib.sha256((directory/path).read_bytes()).hexdigest()!=digest:
            raise ValueError("digest mismatch: "+path)
    costs = defaultdict(list)
    cold = defaultdict(Counter)
    failures = Counter()
    arms = defaultdict(Counter)
    for attempt in load(directory/"attempts.json"):
        if attempt["status"]!="ok":
            failures[attempt["status"]]+=1
            continue
        rows = [json.loads(line) for line in
                (directory/"workers"/(attempt["name"]+".jsonl")).read_text().splitlines()]
        last = rows[-1]
        if last["used"]+last["left"]!=last["cap"] or last["used"]!=sum(last["counts"].values()):
            raise ValueError("ledger mismatch")
        if last["kind"]=="fixed":
            key = last["condition"],last["arm"]
            costs[key].append(last["counts"])
            for row in rows:
                if row["event"]!="task":
                    continue
                bag = arms[(last["condition"],last["arm"],row["drift"])]
                bag["attempted"]+=1
                bag["solved"]+=row["exact"]
                bag["wrong_authorized_solution"]+=row["wrong_authorized_solution"]
                bag["excluded_direct_solutions"]+=row["excluded_direct_solutions"]
                bag["denied_direct_solutions"]+=row["denied_direct_solutions"]
                bag["duplicates"]+=row["trace"]["duplicates"]
                bag["withdrawals"]+=len(row["trace"]["withdrawn"])
                bag["status_"+row["status"]]+=1
        if last["cap"]==0 and last["arm"]=="F" and last["condition"]=="static":
            for row in rows:
                if row["event"]=="probe" and row["split"]=="transfer":
                    cold[row["tier"]]["tested"]+=1
                    cold[row["tier"]]["solved"]+=row["exact"]
    sensitivity = {}
    categories = {}
    for key,records in costs.items():
        label = "/".join(key)
        categories[label] = {k:mean(v.get(k,0) for v in records)
                             for k in sorted({k for v in records for k in v})}
        sensitivity[label] = {str(w):mean(sum(c.values())+(w-1)*c.get("calibration_calls",0)
                                         for c in records) for w in (1,10,40)}
    return dict(hashes_verified=len(load(directory/"hashes.json")),failures=failures,
                cold_by_tier=cold,diagnostics={"/".join(map(str,k)):v for k,v in sorted(arms.items())},
                means_by_category=categories,calibration_weight_sensitivity=sensitivity)

if __name__=="__main__":
    print(json.dumps(inspect(Path(sys.argv[1])),indent=2,sort_keys=True))
