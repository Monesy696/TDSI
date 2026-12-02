"""Re-evaluate every world by independent finite set propagation, not SQL."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent

def compute(d):
    qs=list(itertools.permutations(d["nodes"],2))
    base=set(map(tuple,d["stated"]))
    opts=list(map(tuple,d["optional"]))
    true=set(map(tuple,d["real"]))
    hist=collections.Counter()
    actual=None
    for mask in range(1<<len(opts)):
        g=base|{e for i,e in enumerate(opts) if mask>>i&1}
        connectivity={}
        for x in d["nodes"]:
            known={x}
            while True:
                after=known|{v for u,v in g if u in known}
                if known==after:
                    break
                known=after
            connectivity[x]=known
        both={q for q in qs if q[1] in connectivity[q[0]] and q[0] in connectivity[q[1]]}
        hist.update(both)
        if g==true:
            actual=both
    assert actual is not None
    trit=["+" if hist[q]==1<<len(opts) else "?" if hist[q] else "-" for q in qs]
    return list(map(list,qs)),trit,[q in actual for q in qs],sum(hist.values())

def audit(a):
    a=json.loads(Path(a).read_text())
    raw=(HERE/"data/partial.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==a["fixture"]
    manifest=json.loads(raw)
    bl={f:compute(rec) for f,rec in manifest.items()}
    for f,b in bl.items():
        assert list(b)==a["truth"][f]
    init=[]
    output={}
    for policy,run in a["result"].items():
        labels=dict(zip(map(tuple,bl["asyncio"][0]),bl["asyncio"][1]))
        summary={}
        fit=run["fit"]
        if fit:
            init.append(fit["snapshot_sha"])
            asked=fit["probes"]
            assert len({tuple(q) for q,v in asked})==len(asked)<=5
            assert all(labels[tuple(q)]==v for q,v in asked)
            assert fit["result"]["old_actual"]==a["old_reference"]
            assert not fit["stopped"]
        else:
            assert policy=="wrong"
        for f,app in run["apps"].items():
            assert app["result"]["old_actual"]==a["old_reference"]
            assert app["stopped"]==["no_feedback"] and not app["probes"]
            result=app["result"]["pred"]
            expected=bl[f][1]
            actual=bl[f][2]
            assert len(result)==len(expected)
            summary[f]=dict(n=len(result),old_exact=len(a["old_reference"]),
                 exact=sum(p==y for p,y in zip(result,expected)),
                 trivalent_risk=sum(p not in (None,"?") and p!=y for p,y in zip(result,expected)),
                 realized_wrong=sum(p in ("+","-") and ((p=="+")!=a) for p,a in zip(result,actual)),
                 withheld=result.count(None),unresolved_emitted=result.count("?"),
                 correct_by_truth={k:sum(y==p and y==k for p,y in zip(result,expected)) for k in "+-?"},
                 work=app["result"]["work"],snap=app["snapshot_sha"],
                 payload_bytes=app["payload_bytes"],result_bytes=app["result_bytes"])
        assert len({x["snap"] for x in summary.values()})==1
        if policy=="wrong":
            assert all(x["withheld"]==x["n"] for x in summary.values())
        output[policy]=dict(fit=fit,summary=summary)
    assert len(set(init))==1
    return dict(result=output,origin=a["origin"],capsule_sha=a["capsule_sha"],fixture=a["fixture"])

if __name__=="__main__":
    a,b=map(audit,sys.argv[1:])
    assert a==b
    print(json.dumps(a,sort_keys=True,indent=2))
