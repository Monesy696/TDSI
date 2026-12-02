import base64
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import random
import resource
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
PREV=HERE.parent/"C16-relation-nomination"/"results"/"primary.json.gz.b64"
SOURCE="7ed0da67c33a8a16f518f5995fc7abd74010bffab4eaaa84c8cdec58091dce2e"
ARMS=("reuse","inline","rebuild","without")
IPC=dict(processes=0,to_child=0,from_child=0)


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(path,obj):
    b=enc(obj); path.write_bytes(b)
    return dict(sha=sha(b),size=len(b))


def one(data,path):
    log=[]
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(data))+1
    def accept(x):
        IPC["from_child"]+=len(enc(x))+1
        log.append(x)
    iso.child(data,accept,path)
    assert len(log)==1
    return log[0]


def grid(k,lower):
    rng=random.Random(6041700+k)
    worlds=[]
    for a,b,x in itertools.product(range(8),repeat=3):
        u=lower(a,b)
        y=((u+x+1)%8 if k==0 else (u^x^6) if k==1 else u if k==2 else rng.randrange(8))
        worlds.append([a,b,x,u,y])
    essential=[]
    for i in range(3):
        cov={}
        for r in worlds:
            key=tuple(v for j,v in enumerate(r[:3]) if j!=i)
            cov.setdefault(key,set()).add(r[4])
        essential.append(any(len(c)>1 for c in cov.values()))
    t=[r for r in worlds if (r[3]+3*r[2])%4!=0]
    e=[r for r in worlds if (r[3]+3*r[2])%4==0]
    rng.shuffle(t);rng.shuffle(e)
    return t[:48],e[:32],essential


def main():
    t=time.monotonic()
    raw=gzip.decompress(base64.b64decode(PREV.read_bytes()))
    assert sha(raw)==SOURCE
    prior=json.loads(raw)["worlds"]
    rows={}
    for k,name in enumerate(("xor-plus","plus-xor","alias","noise")):
        base_name="sum" if k==1 else "xor"
        source=prior[base_name]
        ca=source["arms"]["stream"]
        assert all(r=="exact" for r in ca["marks"]) and all(x=="exact" for x in source["arms"]["ordinary"]["marks"])
        original=ca["nomination"]["bundle"]["rule"]
        maps=ca["nomination"]["bundle"]["maps"]
        f,i,j,_,c=original
        # Same ex ante lower contract independently reconstructed from the C16 truth source.
        lower=(lambda a,b:(a^b^c)) if f=="xor" else (lambda a,b:(a+b+c)%8)
        train,exams,essential=grid(k,lower)
        assert len(train)==48 and len(exams)==32
        assert not set((r[3],r[2]) for r in train)&set((r[3],r[2]) for r in exams)
        m,n=source["maps"][i],source["maps"][j]
        public=[[m.index(a),n.index(b),x,y] for a,b,x,u,y in train]
        scope="C17-"+str(k)
        calls=[[scope,2,m.index(a),n.index(b),x] for a,b,x,u,y in exams]
        calls.extend([[scope,1,*calls[0][2:]],["wrong",2,*calls[0][2:]]])
        arms={}
        for arm in ARMS:
            node=dict(scope=scope,version=1,kind=arm,maps=maps,roles=[i,j],
                      rule=original if arm in ("reuse","inline") else None)
            if arm=="rebuild":
                node["history"]=dict(maps=maps,rows=source["public_rows"])
            with tempfile.TemporaryDirectory(prefix="c17-") as d:
                p,q=Path(d)/"prior.json",Path(d)/"bundle.json"
                start=write(p,node)
                n0=one(dict(phase="fit",rows=public,sha=start["sha"]),p)
                assert n0["read_bytes"]==start["size"]
                assert n0["bundle"]["rule"]==(None if arm=="without" else original)
                assert "history" not in n0["bundle"]
                finish=write(q,n0["bundle"])
                final=one(dict(phase="apply",calls=calls,sha=finish["sha"]),q)
                assert final["read_bytes"]==finish["size"] and final["answers"][-2:]==["denied"]*2
                assert sha(q.read_bytes())==finish["sha"]
                labels=[y for *_,y in exams]
                verdict=["refuse" if v is None else
                         "exact" if v==y and all(essential) else "wrong"
                         for v,y in zip(final["answers"][:-2],labels,strict=True)]
            arms[arm]=dict(fit=n0,export=finish,source=start,execution=final,verdict=verdict)
        rows[name]=dict(source_world=base_name,source_rule=original,all_roles_essential=essential,
                       train=train,exam=exams,public=public,calls=calls,arms=arms)
    assert IPC["processes"]==32
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=rows,source_sha=SOURCE,ipc=IPC,
         physical=dict(wall_s=time.monotonic()-t,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                       rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    main()
