import base64
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"CL-FLIGHT-SCHEMA"
FROZEN="58d7df470a1d90a3250baa1e1d9219e9acae846d"
PRIOR="ff411e3f0bf749e3823ed59853ed9939046e3eccef90b540cdae9a94d4bfbc0c"
SNAP="1e0a3f8c302f5223c9a56b5582baf5015e3abed08399614ba5f18309ee6b8710"
PROJ="a07f04ce560404332c7d35186a297a2ad0eda09f6398ce6a658a68ee38e37918"
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso

def sha(x): return hashlib.sha256(x).hexdigest()
def enc(x):return iso.encoded(x)
def read_sources():
    b=gzip.decompress(base64.b64decode((OLD/"results/primary.json.gz.b64").read_bytes()))
    assert sha(b)==PRIOR
    snap=json.loads(b)["arms"]["guarded"]["month"]["7"]["fit"]["result"][0]["state"]
    assert sha(enc(snap))==SNAP
    d=gzip.decompress(base64.b64decode(b"".join(q.read_bytes() for q in sorted((OLD/"data").glob("projection.b64.*")))))
    assert sha(d)==PROJ
    code=subprocess.check_output(["git","show",f'{FROZEN}:{(OLD/"learner.py").relative_to(HERE.parents[4])}']).decode()
    body=code.split('if __name__=="__main__": main()')[0]+(HERE/"worker.py").read_text()
    return snap,json.loads(d)["tables"],body

def shape(row,idx):return [row[0],*[row[i] for i in idx]]

def setup(t):
    W=t["weather"]["11"]; P=t["planes"]
    ranked=sorted(t["flights"]["11"],key=lambda r:sha(f"F01:subject:{r[0]}".encode()))
    train,end=ranked[:128],ranked[128:]
    parents={"u":[shape(x,(4,2,1,5,3)) for x in W],"v":[shape(x,(4,2,3,1,5)) for x in P]}
    native={(a,b) for _,a,b,*_ in W}; plane={p[1]:p[0] for p in P}
    share=({r[3] for r in train if r[3] in plane} &
           {r[3] for r in end if r[3] in plane and (r[1],r[5]) in native})
    chosen=sorted(share)[:4]
    assert len(chosen)==4
    pairs=[[plane[chosen[i]],plane[chosen[i+1]]] for i in (0,2)]
    menus={"witness":train,"no-witness":[r for r in train if r[3] not in chosen]}
    all_w={}
    for k in range(4):
        d=sqlite3.connect(":memory:")
        d.executescript("CREATE TABLE w(id,o,u); CREATE TABLE p(id,t); CREATE TABLE remap(old,new); CREATE TABLE f(id,o,u,t);")
        d.executemany("INSERT INTO w VALUES(?,?,?)",[p[:3] for p in W])
        d.executemany("INSERT INTO p VALUES(?,?)",[p[:2] for p in P])
        d.executemany("INSERT INTO f VALUES(?,?,?,?)",[(a[0],a[1],a[5],a[3]) for a in ranked])
        for i,(a,b) in enumerate(pairs):
            if k&(1<<i):
                d.executemany("INSERT INTO remap VALUES(?,?)",[(a,b),(b,a)])
        mapping={i:(w,p) for i,w,p in d.execute("""
        SELECT f.id,w.id,coalesce(remap.new,p.id) FROM f
        LEFT JOIN w ON f.o=w.o AND f.u=w.u LEFT JOIN p ON f.t=p.t
        LEFT JOIN remap ON p.id=remap.old""")}
        refs=[mapping[r[0]] for r in end]
        anchors=sorted({w for w,p in refs if w is not None})+[-1]
        where={a:set() for a in anchors}
        for w,p in refs:
            if w is not None and p is not None: where[w].add(p)
        all_w[k]=dict(refs=refs,anchors=anchors,fork=[sorted(where[a]) for a in anchors],
                      training={r[0]:mapping[r[0]][1] for r in train})
        d.close()
    f_idx=(3,6,4,1,5,2)
    return parents,{m:[shape(i,f_idx) for i in q] for m,q in menus.items()},[shape(i,f_idx) for i in end],pairs,all_w

def run(path,snap,parents,query,end,pairs,world,arm,wrong=None):
    payload=dict(arm=arm,parents=parents,query=query,end=end,pairs=pairs,anchors=world["anchors"])
    if wrong is not None: payload["normalizer"]=wrong
    measurements=[]
    receipts=[]
    stopped=[]
    meaningful={q[0] for q in query}
    def handle(o):
        if o["op"]=="query":
            c=o["subject"]
            assert arm in ("active","ordinary") and c in meaningful and len(receipts)<2
            assert not any(t["subject"]==c for t in receipts)
            label=world["training"][c]
            receipts.append(dict(subject=c,label=label,spent=1+len(receipts)))
            return {"label":label}
        if o["op"]=="verdict":
            stopped.append("refused_feedback")
            return None
        if o["op"]=="out":
            measurements.append(o)
            return None
        raise RuntimeError(o)
    f=path/"state.json";f.write_bytes(enc(snap))
    iso.child(payload,handle,f)
    assert stopped==["refused_feedback"] and len(measurements)==1
    return dict(out=measurements[0],receipts=receipts,stopped=stopped,request_bytes=len(enc(payload)),
                same_public=sha(enc({k:v for k,v in payload.items() if k!="arm"})))

def main():
    start=time.monotonic()
    snap,t,code=read_sources()
    parents,menus,end,pairs,truth=setup(t)
    all_data={}
    with tempfile.TemporaryDirectory() as v:
        p=Path(v);(p/"learner.py").write_text(code);iso.HERE=p
        for menu,opts in menus.items():
            all_data[menu]={}
            for w in range(4):
                all_data[menu][w]={m:run(p,snap,parents,opts,end,pairs,truth[w],m)
                                    for m in ("structural","guarded","active","ordinary")}
        tested=all_data["witness"][3]["active"]["out"]["normalizer"]
        assert tested
        trap=run(p,snap,parents,menus["witness"],end,pairs,truth[3],"wrong",dict(tested,depends="0"*64))
        assert all(q=="refuse" for q in trap["out"]["fork"])
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(basis=snap,basis_sha=SNAP,source=PROJ,code=sha(code.encode()),pairs=pairs,truth=truth,
                   results=all_data,trap=trap,resources=dict(wall=time.monotonic()-start,
                   direct_child_cpu=usage.ru_utime+usage.ru_stime,rss=usage.ru_maxrss))).decode())

if __name__=="__main__":main()
