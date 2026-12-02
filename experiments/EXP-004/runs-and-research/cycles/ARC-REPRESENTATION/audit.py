"""Recompute roster, isolation boundary payloads and outcomes without importing solver."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def main(source,record):
    x=json.loads(Path(record).read_text())
    files={p.stem:p for p in (Path(source)/"data"/"training").glob("*.json")}
    chosen=sorted(files,key=lambda f:digest(["ARC-TDSI-public-development-v1",f]))[:48]
    assert len(files)==x["pool"]==400 and set(chosen)==set(x["raw"])
    checks={"donor":Counter(),"transfer-development":Counter()}
    count_fit=Counter()
    programs=0
    for i,k in enumerate(chosen):
        row=x["raw"][k]
        blob=files[k].read_bytes()
        t=json.loads(blob)
        assert sha256(blob).hexdigest()==row["task_sha"]
        payload={"demos":t["train"],"inputs":[s["input"] for s in t["test"]]}
        assert digest(payload)==row["visible_sha"]
        gold=[s["output"] for s in t["test"]]
        assert digest(gold)==row["gold_sha"]
        n=row["notes"]
        actual=n["predictions"]
        status="refused" if actual is None else "exact" if actual==gold else "wrong"
        assert status==row["outcome"]
        cohort="donor" if i<24 else "transfer-development"
        assert cohort==row["group"] and n["universe"]==144
        checks[cohort][status]+=1
        if n["programs"]: count_fit[cohort]+=1
        programs+=n["evaluated_pipelines"]
    assert checks==x["results"]
    print(json.dumps(dict(cohorts=checks,has_fit=count_fit,evaluated=programs),sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
