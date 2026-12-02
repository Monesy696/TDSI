"""Recompute the native Git terminal truth with an independent graph evaluator."""
import hashlib
import json
from pathlib import Path
import sys

def sha(o):
    return hashlib.sha256(json.dumps(o,separators=(",",":"),sort_keys=True).encode()).hexdigest()

def summaries(path):
    raw=json.loads(Path(path).read_text())
    roles=[dict(g)[v] for g,v in zip(raw["graphs"],raw["versions"])]
    truth=[]
    ancestry=[]
    for g,tests,observed in zip(raw["graphs"],raw["test"],raw["gold"]):
        a=dict(g)
        # Independent fixed point in graph topological order by resolving ready nodes.
        closure={}
        pending=set(a)
        while pending:
            ready=[x for x in pending if set(a[x])<=closure.keys()]
            assert ready
            for x in ready:
                closure[x]={x}.union(*(closure[p] for p in a[x]))
            pending.difference_update(ready)
        ancestry.append(closure)
        result=dict(low=[x in closure[r] for r,x in tests["low"]],
                    up=[x in closure[r] and x not in closure[s] for r,s,x in tests["up"]])
        assert result==observed
        truth.append(result)
    report={}
    for arm,rec in raw["records"].items():
        probes=rec["payments"]
        assert len(probes)<=10 and len({(x["epoch"],tuple(x["q"])) for x in probes})==len(probes)
        for q in probes:
            r,*xs=q["q"]
            if q["epoch"]==0:
                assert r in roles[0] and int(xs[0][:4],16)%2==0
                expected=xs[0] in ancestry[0][r]
            else:
                assert q["epoch"]==1 and {r,xs[0]}==set(roles[0])
                expected=xs[1] in ancestry[1][r] and xs[1] not in ancestry[1][xs[0]]
            assert expected is q["value"]
        assert all(sum(q["epoch"]==i for q in probes)<=5 for i in (0,1))
        apps=[e for e in rec["trace"] if e["phase"]=="apply"][:3]
        assert [e["epoch"] for e in apps]==[0,1,2]
        result=[]
        for epoch,e in enumerate(apps):
            a=e["result"]
            assert e["blocking"]==1 and a["canary"]
            blocks=[]
            for k,f in (("low","low"),("up","high")):
                t=truth[epoch][k]
                z=a[f]
                assert len(t)==len(z)
                blocks.append(dict(n=len(t),positive=sum(t),
                    exact=sum(x is y for x,y in zip(t,z)),
                    wrong=sum(y is not None and x is not y for x,y in zip(t,z)),
                    refuse=z.count(None)))
            result.append(dict(lower=blocks[0],upper=blocks[1],old=a["old"],up=a["up"],cost=a["cost"]))
        assert len({sha(i["old"]) for i in result})==1
        if result[2]["up"] is not None:
            assert result[1]["up"]==result[2]["up"]
            assert result[2]["up"]["depends"]==sha(result[2]["old"])
            neg=rec["trace"][-1]
            assert neg["phase"]=="apply" and neg["result"]["high"]==[None]*5
        report[arm]=dict(phases=result,probes=probes,
            total_cost={k:sum(e["result"]["cost"][k] for e in rec["trace"])
                        for k in ("calls","edges","vm100")},
            snapshot_bytes=sum(e["snapshot_bytes"] for e in rec["trace"]),
            payload_bytes=sum(e["payload_bytes"] for e in rec["trace"]))
    return dict(report=report,graphs=[dict(nodes=len(g),sha=sha(g)) for g in raw["graphs"]],
                terminal_sha=sha(raw["test"]))

if __name__=="__main__":
    a,b=map(summaries,sys.argv[1:])
    assert a==b
    print(json.dumps(a,indent=2,sort_keys=True))
