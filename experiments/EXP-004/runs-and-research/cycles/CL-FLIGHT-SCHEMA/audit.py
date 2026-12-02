import base64
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent

def sha(b): return hashlib.sha256(b).hexdigest()
def sig(x):return sha(json.dumps(x,separators=(",",":"),sort_keys=True).encode())
def oracle():
    raw=gzip.decompress(base64.b64decode(b"".join(p.read_bytes() for p in sorted((HERE/"data").glob("projection.b64.*")))))
    t=json.loads(raw)["tables"]
    results={}
    pays={}
    for m,W in t["weather"].items():
        w={(a,b):i for i,a,b,*_ in W}; p={r[1]:r[0] for r in t["planes"]}
        rows=sorted(t["flights"][m],key=lambda r:sha(f"F01:subject:{r[0]}".encode()))
        natural=rows[128:]; inputs=list(natural)
        if m=="11":
            for i,x,k,l,*_ in W:
                if sum(v[3]==l and v[1]==x for v in W)>1:
                    inputs.append([-1-i,x,None,None,None,k,l])
        d={"u":[w.get((r[1],r[5])) for r in inputs]}
        pays[m]={"u":{r[0]:w.get((r[1],r[5])) for r in rows[:128]},
                 "v":{r[0]:p.get(r[3]) for r in rows[:128]}}
        anchors=sorted({v for v in d["u"][:64] if v is not None})+[-1]
        sets={k:set() for k in anchors}
        for r,i in zip(natural,d["u"]):
            if i is not None and r[3] in p: sets[i].add(p[r[3]])
        if m!="1": d["v"]=[p.get(r[3]) for r in inputs]
        results[m]=dict(scores=d,anchors=anchors,compound=[sorted(sets[x]) for x in anchors],
                        natural=len(natural),tripwire=len(inputs)-len(natural))
    return sha(raw),results,pays

def stats(got, want):
    assert len(got)==len(want)
    return dict(n=len(want),exact=sum(a==b for a,b in zip(got,want)),
                wrong=sum(a!="refuse" and a!=b for a,b in zip(got,want)),
                refuse=got.count("refuse"),correct_no_match=sum(a is None and b is None for a,b in zip(got,want)))

def apply(app,goal):
    assert app["verdict"]==["no_feedback"] and not app["receipts"]
    rec,o=app["result"]
    n=goal["natural"]
    result={k:dict(natural=stats(r[:n],goal["scores"][k][:n]),tripwire=stats(r[n:],goal["scores"][k][n:]))
            for k,r in rec["joined"].items()}
    if "u:v" in rec["forks"]: result["fork"]=stats(rec["forks"]["u:v"],goal["compound"])
    return dict(scores=result,validation=o["validation"],work=o["work"],
                request_bytes=app["request_bytes"],restore=app["restore"])

def check(file):
    x=json.loads(Path(file).read_text())
    origin,g,pays=oracle()
    assert x["projection"]==origin and x["references"]==g
    out={}
    for key,a in x["arms"].items():
        summary={}
        total=0
        old=None
        for m in ("1","7","11"):
            s=a["month"][m]
            f=s["fit"]; app=s["app"]
            if f is not None:
                for r in f["receipts"]:
                    assert pays[m][r["target"]][r["subject"]]==r["reference"]
                    total+=1
                    assert total==r["spent"]<=4
                assert len(f["receipts"])<=2
                assert len(f["budget_negative"])==1
                assert f["budget_negative"][0]==dict(accepted=False,cost=10,spent_after=total,spent_before=total)
                old=f["result"][-1]["state"]
            assert app["restore"]["sha"]==sig(old)
            summary[m]=dict(learned=old,fit=f,apply=apply(app,g[m]))
        assert total==a["paid"]
        out[key]=dict(month=summary,total_paid=total)
    return dict(arms=out,stale=apply(x["stale"],g["11"]),wrong=apply(x["wrong"],g["11"]))

if __name__=="__main__":
    first,second=map(check,sys.argv[1:])
    assert first==second
    print(json.dumps(first,indent=2,sort_keys=True))
