"""Frozen simulated observations and terminal witness validation."""
import hashlib
import json
from pathlib import Path
import random
import resource
import sys
import tempfile
import time

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=here
N=24
ARMS=("bits","list","rebuild","removed")


def enc(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def instance(seed):
    prng=random.Random(seed)
    raw=list(range(N))
    prng.shuffle(raw)
    fork=((0,1),(0,2),(1,3),(2,3),(3,4),(2,5))
    chain=((0,2),(1,2),(2,3),(3,4),(4,5))
    edges=sorted((raw[g*6+a],raw[g*6+b]) for g in range(4)
                 for a,b in (fork if seed%2 else chain))
    jump={}
    for g in range(4):
        perm=prng.sample(range(6),6)
        jump.update({raw[g*6+i]:raw[((g+1)%4)*6+perm[i]] for i in range(6)})
    pairs=sorted(((x,y) for x in raw for y in raw if x!=y),
                 key=lambda p:digest(f"node-eval:{seed}:{p[0]}:{p[1]}".encode()))[:96]
    return edges,jump,pairs


def truth(edges):
    ok=[[a==b for b in range(N)] for a in range(N)]
    for x,y in edges:
        ok[x][y]=True
    for k in range(N):
        for i in range(N):
            for j in range(N):
                ok[i][j]|=ok[i][k] and ok[k][j]
    return ok


def put(folder,name,obj):
    dest=folder/name
    b=enc(obj)
    dest.write_bytes(b)
    return dest,len(b),digest(b)


def one(inp,path=None,queries=None):
    msgs=[]
    def handle(o):
        if queries is not None and set(o)=={"probe"}:
            assert not msgs
            return queries(o["probe"])
        assert not msgs
        msgs.append(o)
    iso.child(inp,handle,path)
    assert len(msgs)==1
    return msgs[0]


def main():
    start=time.monotonic()
    out={}
    for seed in (8801,8802,8803,8804):
        edges,jump,targets=instance(seed)
        true=truth(edges)
        vi=[(i,j) for i,j in edges if not true[j][i]]
        assert len(vi)==len(edges)
        scope=f"DAG-{seed}-v1"
        out[seed]={}
        for arm in ARMS:
            src=one(dict(phase="build",edges=edges,scope=scope,kind="bits" if arm=="bits" else "list"))
            n=src["node"]
            assert n["scope"]==scope and len(n["rows"])==N
            for x,q in enumerate(n["rows"]):
                present={i for i in range(N) if q>>i&1} if n["kind"]=="bits" else set(q)
                assert present=={y for y in range(N) if true[x][y]}
            if arm=="rebuild":
                saved={"edges":edges}
            elif arm=="removed":
                saved={"disabled":True}
            else:
                saved=n
            with tempfile.TemporaryDirectory() as f:
                p1,s1,h1=put(Path(f),"lower.json",saved)
                qs={}
                def ask(i):
                    if type(i) is not int or not 0<=i<N or i in qs or len(qs)>=5:
                        raise ValueError("illegal query")
                    qs[i]=jump[i]
                    return {"y":qs[i]}
                got=one(dict(phase="acquire",arm=arm,scope=scope,sha=h1),p1,ask)
                assert len(qs)==5 and got["bytes"]==s1
                assert got["node_calls"]==(0 if arm=="removed" else N)
                assert got["denied"]==(0 if arm=="removed" else 2)
                p2,s2,h2=put(Path(f),"upper.json",got["upper"])
                final=one(dict(phase="apply",scope=scope,sha=h2,targets=targets),p2)
                assert len(final["selected"])==96 and final["bytes"]==s2
            marks=[]
            for (x,y),ans in zip(targets,final["selected"],strict=True):
                if ans is None:
                    marks.append("refused")
                else:
                    a,b=ans
                    marks.append("valid" if qs.get(a)==b and jump[a]==b and true[x][a] and true[b][y]
                                 else "wrong")
            out[seed][arm]=dict(edges=edges,lower=src,lower_runtime_sha=h1,paid=list(qs.items()),
                               targets=targets,acquired=got,terminal=final,status=marks,
                               lower_write=s1,upper_write=s2,verified_entries=N*N,strict_negative=len(vi))
    r,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=out,physical=dict(wall_s=time.monotonic()-start,
          cpu_s=r.ru_utime+r.ru_stime+c.ru_utime+c.ru_stime,rss_kib=r.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    main()
