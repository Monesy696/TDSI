from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

def audit(raw):
    totals={}
    pairs=[]
    for w in raw["worlds"]:
        s=w["truth"]
        mapping=w["source_terms"]
        digest=hashlib.sha256(json.dumps(mapping,separators=(",",":")).encode()).hexdigest()
        assert digest==w["source_hash"]
        p=lambda x,a:(x&a).bit_count()%2
        y=lambda x,j:p(x,s["slopes"][j])^s["bias"][j]
        def f(x,k):
            a,b=y(x,0),y(x,1)
            u,v,z=s["mix_bits"]
            return ((x>>6)&1)^(((x>>3)&(x>>5))&1) if k=="shift" else (a*b)^u^(v*a)^(z*b)
        def ev(x,ts):
            return sum((x|t)==x for t in ts)&1
        assert all([ev(x,u) for u in mapping]==[y(x,0),y(x,1)] for x in range(256))
        evidence={}
        counters={}
        for r in w["records"]:
            arm,k=r["arm"],r["tag"]
            assert r["public"]["source_raw"]==w["source_raw"]
            received=r["public"]["stage2_raw"]
            assert evidence.setdefault(k,received)==received
            assert all(label==f(x,k) for x,label in received)
            xs=set(range(256))-{x for x,_ in received}
            ts=r["submission"]["terms"] if r["submission"] else None
            e=sum(ev(x,ts)!=f(x,k) for x in xs) if ts is not None else 0
            assert all(a[1] is None for a in r["trace"] if a[0]["op"]=="submit")
            expected={"status":("wrong" if e else "valid") if ts is not None else ("refused" if r["submission"] else "budget"),
                "opportunities":len(xs),"evaluated":len(xs) if ts is not None else 0,"wrong_points":e}
            assert r["verdict"]==expected
            c=counters.setdefault(arm,Counter())
            c[k+"_"+expected["status"]]+=1
            c["wrong_points"]+=e
            c["blind_evaluated"]+=expected["evaluated"]
        for arm,acct in w["accounts"].items():
            costs=Counter()
            for e in acct["events"]:
                costs[e["task"]]+=e["charged"]
                assert sum(costs.values())==e["after"]
            assert sum(costs.values())==acct["cost"]
            counters[arm].update({"proxy":acct["cost"]})
            counters[arm].update({"cost_"+k:v for k,v in costs.items()})
            totals.setdefault(arm,Counter()).update(counters[arm])
        pairs.append({"seed":w["seed"],"metrics":counters})
    return {"totals":totals,"pairs":pairs}

if __name__=="__main__":
    a,b=[json.loads(Path(x).read_text()) for x in sys.argv[1:]]
    del a["physical"];del b["physical"]
    assert a==b
    print(json.dumps(audit(a),indent=2,sort_keys=True))
