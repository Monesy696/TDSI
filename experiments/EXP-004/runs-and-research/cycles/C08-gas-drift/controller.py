"""C08 terminal evaluator; no final labels or scoring feedback enter the child."""
import hashlib
import io
import json
import math
from pathlib import Path
import resource
import sys
import time
import zipfile

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/"W00"/"gate"))
# Avoid importing this file when importing the older gate module's run.py.
if sys.modules.get("run") is not None:
    raise RuntimeError("run module already loaded")
import run as iso
iso.HERE=here
SHA="98fe3a30981a222dd4518fbcc3dddd45d5c0ce9b03ef6dc6fe5cf7a04cfbff5e"
N=(445,1244,1586,161,197,2300,3613,294,470,3600)
ARMS={"uniform","confidence","distance","pooled","recent","trust"}


def fetch(path):
    assert path.stat().st_size<15_000_000 and hashlib.sha256(path.read_bytes()).hexdigest()==SHA
    result={}
    with zipfile.ZipFile(path) as z:
        for j,n in enumerate(N,1):
            with z.open(f"batch{j}.dat") as f:
                rows=[]
                for line in f:
                    label, *fields=line.split()
                    a,b=label.split(b";")
                    assert len(fields)==128 and 1<=int(a)<=6
                    vec=[float(fields[i].split(b":")[1]) for i in range(0,128,8)]
                    assert all(map(math.isfinite,vec)) and math.isfinite(float(b))
                    rows.append((vec,int(a),float(b)))
            assert len(rows)==n
            result[j]=rows
    return result


def valid(seq,n,k):
    if not isinstance(seq,list) or len(seq)!=k or any(type(i) is not int or not 0<=i<n for i in seq) or len(set(seq))!=k:
        raise ValueError("invalid review plan")
    return set(seq)


def evaluate(raw,ds):
    assert set(raw["blocks"])=={"8","9","10"}
    ranges={i:[] for i in range(1,7)}
    for b in range(1,8):
        for _,label,c in ds[b]:
            ranges[label].append(c)
    bounds={i:(min(c),max(c)) for i,c in ranges.items()}
    out={}
    for b in range(8,11):
        z=raw["blocks"][str(b)]
        rows=ds[b]; n=len(rows); p=z["pred"]
        assert len(p)==n and set(p)<=set("123456") and set(z["check"])==ARMS
        wrong={i for i,(_,y,_) in enumerate(rows) if int(p[i])!=y}
        support={i for i,(_,y,c) in enumerate(rows) if bounds[y][0]<=c<=bounds[y][1]}
        by={}
        for arm,checks in z["check"].items():
            valid(checks,n,32)
            by[arm]={}
            for k in (8,32):
                ck=valid(checks[:k],n,k)
                missed=wrong-ck
                by[arm][str(k)]=dict(caught=len(wrong&ck),unchecked_wrong=len(missed),
                    auto=n-k,support_unchecked_wrong=len(missed&support),support_auto=len(support-ck))
        out[b]=dict(n=n, base_wrong=len(wrong),support=len(support),
                    base_support_wrong=len(wrong&support), policies=by)
    return out


def main(path):
    start=time.monotonic()
    ds=fetch(path)
    message={"base":[[x,y] for x,y,_ in ds[1]],
             "history":[[b,[[x,y] for x,y,_ in ds[b]]] for b in range(2,8)],
             "live":[[b,[x for x,_,_ in ds[b]]] for b in range(8,11)]}
    o=[]
    iso.child(message,o.append)
    assert len(o)==1 and o[0]["history"]==sum(N[1:7])
    metrics=evaluate(o[0],ds)
    # Exercise the real evaluator with deliberately invalid output, not a class-only unit test.
    checks=o[0]["blocks"]["8"]["check"]["trust"]
    bad=[checks[0]]+checks[:-1]
    o[0]["blocks"]["8"]["check"]["trust"]=bad
    try:
        evaluate(o[0],ds)
    except ValueError as e:
        assert str(e)=="invalid review plan"
    else:
        raise AssertionError("duplicate allowed")
    finally:
        o[0]["blocks"]["8"]["check"]["trust"]=checks
    self,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(json.dumps(dict(archive_sha256=SHA,trace=o[0],metrics=metrics,
        unique_labeled_base=len(ds[1]),unique_labeled_historical=sum(N[1:7]),
        oracle_is_simulated=True,negative_replay="duplicate plan rejected",
        physical=dict(wall_s=time.monotonic()-start,rss_kib=self.ru_maxrss,child_rss_kib=c.ru_maxrss,
          cpu_s=self.ru_utime+self.ru_stime+c.ru_utime+c.ru_stime)),
        allow_nan=False,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main(Path(sys.argv[1]))
