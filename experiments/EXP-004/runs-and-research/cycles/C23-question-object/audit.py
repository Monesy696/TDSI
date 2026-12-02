"""Rebuild hypothesis extensions, menu identifiability, and every paid decision."""
import base64
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys


def seal(o):
    data=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(data).hexdigest(),size=len(data))


def analyse(a,b):
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    f=Path(__file__).resolve().parent.parent/"C21-typed-relations/results/primary.json.gz.b64"
    old=gzip.decompress(base64.b64decode(f.read_bytes()))
    assert hashlib.sha256(old).hexdigest()==a["archive_sha"]=="d2bf22555a87534e935899d19721be690bfe50fa1e9a720435043cd816a12262"
    w=json.loads(old)["worlds"]["alias"]
    fit=w["arms"]["indexed"]["tape"][1]["fit"]
    assert fit["surviving"]==a["hypotheses"] and fit["state"]["view"] is None
    h=fit["surviving"]; index=fit["state"]["base"]
    rows=w["legal_edges"]
    ext=[]
    for r,fwd,s,rev in h:
        R={(w,v) if fwd else (v,w) for k,v,w in rows if k==r}
        S={(w,v) if rev else (v,w) for k,v,w in rows if k==s}
        ext.append({(x,y) for x,z in R for v,y in S if z==v and x%5==0 and z%5 in (1,2)
                   and y%5 in (3,4)})
    split=tuple(a["split"]); canary=tuple(a["canary"])
    assert split==(20,23) and canary==(5,18) and ((split in ext[0])!=(split in ext[1]))
    assert not any(canary in e for e in ext)
    slots=list(map(tuple,a["goals"]))
    assert slots==[(5*i,5*i+3+j) for i in range(5,16) for j in (0,1)]+[(5*i,5*(i-1)+3) for i in range(6,14)]
    assert len(set(slots))==30
    assert sum((p in ext[0])!=(p in ext[1]) for p in slots)==22
    cells={}
    for ch,m in a["schedules"].items():
        pairs=list(map(tuple,m["menu"]))
        assert pairs==[(0,8),(5,13),(10,18),(15,23),split if ch=="split" else (0,13)]
        assert not set(slots)&set(pairs+[canary]) and canary not in pairs
        grid=[[p in e for e in ext] for p in pairs]
        assert [p for p,(x,y) in zip(pairs,grid,strict=True) if x!=y]==([split] if ch=="split" else [])
        cells[ch]={}
        for mode,w2 in m["worlds"].items():
            base=ext[0 if mode in ("law-a","contradiction") else 1]
            truth=set(base)
            if mode=="contradiction": truth.add(canary)
            if mode=="hidden-mismatch": truth.remove(split) if split not in ext[0] else truth.add(split)
            assert list(map(list,sorted(truth)))==w2["truth"]
            cells[ch][mode]={}
            for arm,z in w2["arms"].items():
                chosen=4 if ch=="split" and arm in ("object","ordinary") else 0
                s=dict(base=index,arm=arm,live=h,question=None,winner=None); costs=Counter()
                phase=[]
                for i,cp in enumerate(z["checkpoints"]):
                    op=dict(base=index,winner=s["winner"])
                    assert seal(op)==cp["runtime"] and seal(s)==cp["snapshot"]
                    n=0 if s["winner"] is None else len(slots)
                    values=([None]*len(slots) if not n else [p in ext[h.index(s["winner"])] for p in slots])
                    assert cp["output"]==dict(values=values,evaluations=n,read_bytes=cp["runtime"]["size"])
                    costs["bytes_read"]+=cp["runtime"]["size"]
                    costs["bytes_written"]+=cp["runtime"]["size"]+cp["snapshot"]["size"]
                    costs["evaluations"]+=n
                    marks=["refuse" if v is None else "exact" if v==(p in truth) else "wrong"
                           for p,v in zip(slots,values,strict=True)]
                    assert cp["marks"]==marks
                    phase.append(dict(Counter(marks)))
                    if i==0:
                        q=dict(pair=list(pairs[chosen]),predictions=grid[chosen],phase=1,
                               prior=seal(h)["sha"],authorization=seal(m["menu"])["sha"])
                        assert cp["plan"]==dict(question=q,grid=grid,evaluations=10,read_bytes=cp["snapshot"]["size"])
                        s["question"]=q
                        out=seal(s)
                        assert cp["question_snapshot"]==out
                        bit=pairs[chosen] in truth
                        live=[r for r,e in zip(h,ext,strict=True) if (pairs[chosen] in e)==bit]
                        assert cp["asked"]==dict(label=bit,survivors=live,evaluations=2,read_bytes=out["size"])
                        assert z["ledger"][0]==dict(pair=q["pair"],member=bit,spent=1,kind="challenge")
                        s["live"]=live
                        costs["bytes_read"]+=cp["snapshot"]["size"]+out["size"]
                        costs["bytes_written"]+=out["size"]
                        costs["evaluations"]+=12
                    elif i==1:
                        assert z["ledger"][1]==dict(pair=list(canary),member=canary in truth,spent=2,kind="audit")
                        live=[r for r in s["live"] if (canary in ext[h.index(r)])==(canary in truth)]
                        sel=live[0] if len(live)==1 else None
                        assert cp["check"]==dict(label=canary in truth,survivors=live,winner=sel,
                                                 evaluations=len(s["live"]),read_bytes=cp["snapshot"]["size"])
                        costs["bytes_read"]+=cp["snapshot"]["size"]
                        costs["evaluations"]+=len(s["live"])
                        s.update(live=live,winner=sel)
                assert len(z["checkpoints"])==3 and len(z["ledger"])==2
                assert phase[:2]==[{"refuse":30}]*2
                cells[ch][mode][arm]=dict(epochs=phase,cost=dict(costs),question=s["question"]["pair"],
                                         after_audit=len(s["live"]),paid=len(z["ledger"]))
            assert cells[ch][mode]["object"]["epochs"]==cells[ch][mode]["ordinary"]["epochs"]
            assert cells[ch][mode]["object"]["question"]==cells[ch][mode]["ordinary"]["question"]
        assert a["ipc"]["processes"]==144
        for arm in ("object","ordinary","fixed"):
            if ch=="no-split" or arm=="fixed":
                assert all(cells[ch][m][arm]["epochs"][-1]=={"refuse":30} for m in m["worlds"])
            else:
                for mode in ("law-a","law-b"):
                    assert cells[ch][mode][arm]["epochs"][-1]=={"exact":30}
                assert cells[ch]["contradiction"][arm]["epochs"][-1]=={"refuse":30}
                assert cells[ch]["hidden-mismatch"][arm]["epochs"][-1]=={"exact":8,"wrong":22}
    for arm in ("object","ordinary","fixed"):
        for law in ("law-b","hidden-mismatch"):
            z=a["schedules"]["no-split"]["worlds"]
            assert z["law-a"]["arms"][arm]["ledger"]==z[law]["arms"][arm]["ledger"]
        z=a["schedules"]["split"]["worlds"]
        assert z["law-a"]["arms"][arm]["ledger"]==z["hidden-mismatch"]["arms"][arm]["ledger"]
    return dict(cells=cells,logical_equivalence=True,physical=[a["physical"],b["physical"]],
                ipc=a["ipc"],outside_family_risk=True,human_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(f)) for f in sys.argv[1:])),sort_keys=True,indent=2))
