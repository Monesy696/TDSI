import hashlib
import json
from pathlib import Path
import sys

def sig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def score(p,g):
    assert len(p)==len(g)
    return dict(exact=sum(x==y for x,y in zip(p,g)),wrong=sum(x!="refuse" and x!=y for x,y in zip(p,g)),refuse=p.count("refuse"))

def verify(path):
    x=json.loads(Path(path).read_text())
    assert sig(x["basis"])==x["basis_sha"]
    result={}
    truth=x["truth"]
    origin=truth["0"]
    for key,w in truth.items():
        k=int(key)
        swap={}
        for i,(a,b) in enumerate(x["pairs"]):
            if (k>>i)&1: swap.update({a:b,b:a})
        refs=[[o,swap.get(p,p)] for o,p in origin["refs"]]
        assert refs==w["refs"]
        assert w["training"]=={f:swap.get(z,z) for f,z in origin["training"].items()}
        pairs={(a,b) for a,b in refs if a is not None and b is not None}
        assert w["fork"]==[sorted(b for c,b in pairs if c==a) for a in w["anchors"]]
    for name,env in x["results"].items():
        common=set()
        data={}
        for w,arms in env.items():
            row={}
            for a,y in arms.items():
                common.add(y["same_public"])
                out=y["out"];g=truth[w]
                assert y["stopped"]==["refused_feedback"]
                assert len(y["receipts"])<=2
                keep=set(range(4))
                for i,r in enumerate(y["receipts"],1):
                    assert r["spent"]==i and g["training"][str(r["subject"])]==r["label"]
                    keep={m for m in keep if truth[str(m)]["training"][str(r["subject"])]==r["label"]}
                if a=="structural": assert out["support"]==[0]
                else: assert set(out["support"])==keep and int(w) in keep
                row[a]=dict(physical=score(out["direct"],[v for _,v in g["refs"]]),
                    weather=score(out["weather"],[u for u,_ in g["refs"]]),
                    fork=score(out["fork"],g["fork"]),paid=len(y["receipts"]),support=out["support"],
                    compiled=out["normalizer"],cost=out["work"],request_bytes=y["request_bytes"])
            data[w]=row
        assert len(common)==1
        result[name]=dict(worlds=data,same_public=next(iter(common)))
    trap=x["trap"]["out"]
    assert set(trap["direct"]+trap["fork"])=={"refuse"} and trap["weather"]==[u for u,v in truth["3"]["refs"]]
    return dict(basis=x["basis_sha"],fork_refused=len(trap["fork"]),result=result,pairs=x["pairs"])

if __name__=="__main__":
    a,b=map(verify,sys.argv[1:])
    assert a==b
    print(json.dumps(a,indent=2,sort_keys=True))
