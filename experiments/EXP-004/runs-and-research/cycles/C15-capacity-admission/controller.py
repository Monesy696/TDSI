import hashlib
import itertools
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
METHODS=("cue","ordinary","A","B","both")
IPC=dict(processes=0,to_child=0,from_child=0)
OBSERVED=(0,1,2,4)


def enc(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def one(a,p=None):
    got=[]
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    def handle(o):
        IPC["from_child"]+=len(enc(o))+1
        got.append(o)
    iso.child(a,handle,p)
    assert len(got)==1
    return got[0]


def flow(k):
    # The future-compatibility assignment is host-only until all admission commits.
    cells=[]
    for cue in "AB":
        other=chr(131-ord(cue))
        cells.extend([(cue,cue)]*k+[(cue,other)]*(4-k))
    return cells


def rows(ix):
    return [dict(kind=k,code=(3,5,6,7)[(ix+int(k=="B"))%4],past_hits=0,
                 marker=sha(enc(["C15-host-evidence",ix,k]))[:16]) for k in "AB"]


def oracle(p,x):
    axes,k=p
    little=f"{x:03b}"[::-1]
    return int("".join(little[i] for i in axes)[::-1],2)^k


def run():
    t=time.monotonic()
    w={}
    obs=0
    for regime,k in (("informative",3),("uninformative",2)):
        for j,(cue,future) in enumerate(flow(k)):
            data=rows(j)
            methods={}
            with tempfile.TemporaryDirectory(prefix="c15-") as d:
                d=Path(d)
                cap=len(enc(dict(rows=data[:1],epoch=0)))
                assert cap==len(enc(dict(rows=data[1:],epoch=0)))
                for arm in METHODS:
                    public=dict(phase="admit",rows=data,method=arm,cue=cue,accuracy_quarters=k)
                    chosen=one(public)
                    s=chosen["snapshot"]
                    b=enc(s)
                    assert s["epoch"]==0
                    assert len(s["rows"])==(2 if arm=="both" else 1)
                    assert all(r in data for r in s["rows"])
                    assert b==enc(dict(rows=s["rows"],epoch=0))
                    if arm!="both":
                        assert len(b)==cap
                        evicted=next(r for r in data if r not in s["rows"])
                        assert evicted["marker"].encode() not in b
                    p=d/(arm+".json")
                    p.write_bytes(b)
                    methods[arm]=dict(admission=chosen,meta=dict(sha=sha(b),size=len(b)))
                # The new operator is trained only after all five files are committed.
                p=((1,0,2) if j%2 else (2,1,0),j)
                full=[oracle(p,x) for x in range(8)]
                examples=[[x,full[x]] for x in OBSERVED]
                assert all(r["code"] not in OBSERVED for r in data)
                obs+=len(examples)
                result=one(dict(phase="fit",examples=examples))
                assert result["fit"] is not None and result["matching"]==1
                assert [oracle(result["fit"],x) for x in range(8)]==full
                cert=dict(program=result["fit"],type=future)
                other=next(r["kind"] for r in data if r["kind"]!=future)
                calls=[[1,future],[1,other],[0,future]]
                exact=next(r for r in data if r["kind"]==future)
                expected=[future,exact["marker"],full[exact["code"]]]
                for arm,r in methods.items():
                    r["apply"]=one(dict(phase="apply",sha=r["meta"]["sha"],certificate=cert,calls=calls),
                                   d/(arm+".json"))
                    answer,negative,denied=r["apply"]["outcomes"]
                    assert negative is None and denied=="denied"
                    assert r["apply"]["read_bytes"]==r["meta"]["size"]
                    r["score"]="refuse" if answer is None else "exact" if answer==expected else "wrong"
            w[f"{regime}-{j}"]=dict(regime=regime,slot=j,accuracy_quarters=k,cue=cue,
              future=future,rows=data,cap=cap,examples=examples,fit=result,truth=full,
              certificate=cert,calls=calls,methods=methods)
    assert IPC["processes"]==176 and obs==64
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=w,ipc=IPC,adapter_examples=obs,
      physical=dict(wall_s=time.monotonic()-t,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                    rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
