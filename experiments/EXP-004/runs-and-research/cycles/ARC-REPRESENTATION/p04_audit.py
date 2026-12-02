"""Independently audit scope and exact predictions on pinned P04 real tasks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def main(source,log):
    raw=json.loads(Path(log).read_bytes())
    source=Path(source)/"corpus"
    counts={k:Counter() for k in raw["totals"]["all-real"]}
    costs=Counter()
    cases=0
    for key,r in raw["raw"].items():
        if r["group"]=="control":
            continue
        cases+=1
        b=(source/(key+".json")).read_bytes()
        assert sha256(b).hexdigest()==r["file_sha"]
        t=json.loads(b); terminal=t["test"][2]["output"]
        assert digest(terminal)==r["terminal_sha"]
        assert digest(dict(demos=t["train"],inputs=[q["input"] for q in t["test"]]))==r["visible_sha"]
        for arm,a in r["arms"].items():
            rec=a["receipts"]
            assert len(rec)==a["cost"]<=1 and len(rec)==int(a["submission"]["selected"] is not None)
            for receipt in rec:
                j=receipt["index"]
                assert j in (0,1) and receipt["debit"]==1 and a["submission"]["selected"]==j
                assert digest(t["test"][j]["output"])==receipt["receipt_sha"]
            z=a["submission"]["prediction"]
            value="refuse" if z is None else "exact" if z==terminal else "wrong"
            assert value==a["score"]
            counts[arm][value]+=1
            costs[arm]+=len(rec)
    assert cases==30
    for arm,stat in raw["totals"]["all-real"].items():
        assert costs[arm]==stat["cost"] and counts[arm]==stat["scores"]
    print(json.dumps(dict(real_cases=cases,counts=counts,spent=costs),sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
