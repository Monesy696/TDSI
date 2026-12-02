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
ARM=("stream","ordinary","removed")
WORLDS=("xor","sum","other","ambiguous","noise")
IPC={"processes":0,"to_child":0,"from_child":0}


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save(p,x):
    b=enc(x); p.write_bytes(b)
    return {"sha":sha(b),"size":len(b)}


def one(a,p=None):
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    out=[]
    def accept(x):
        IPC["from_child"]+=len(enc(x))+1
        out.append(x)
    iso.child(a,accept,p)
    assert len(out)==1
    return out[0]


def mapper(p,x):
    perm,mask=p
    bit=f"{x:03b}"[::-1]
    return int("".join(bit[t] for t in perm)[::-1],2)^mask


def instance(family,number):
    rng=random.Random(6041600+number)
    params=[(rng.sample(range(3),3),rng.randrange(8)) for _ in range(4)]
    maps=[[mapper(p,x) for x in range(8)] for p in params]
    rows=[]
    for a,b,c,d in itertools.product(range(8),repeat=4):
        if family in ("xor","ambiguous") and c!=(a^b^5):
            continue
        if family=="sum" and c!=(a+d+2)%8:
            continue
        if family in ("other","ambiguous") and d!=(a+b+3)%8:
            continue
        rows.append([a,b,c,d])
    pair=(0,3) if family=="sum" else (0,1)
    train=[]; test=[]
    for r in rows:
        (test if (r[pair[0]]+3*r[pair[1]])%4==0 else train).append(r)
    rng.shuffle(train); rng.shuffle(test)
    return maps,train[:48],test[:32],pair


def human_encode(row,true_maps):
    return [p.index(value) for p,value in zip(true_maps,row,strict=True)]


def main():
    clock=time.monotonic()
    worlds={}
    for ix,world in enumerate(WORLDS):
        maps,train,test,split=instance(world,ix)
        assert len(train)==48 and len(test)==(16 if world=="ambiguous" else 32)
        calibrated=[[[x,m[x]] for x in (0,1,2,4)] for m in maps]
        fitted=one(dict(phase="prior",examples=calibrated))["fits"]
        adapters=[]
        for (p,n),m in zip(fitted,maps,strict=True):
            assert n==1 and [mapper(p,x) for x in range(8)]==m
            adapters.append(p)
        public_rows=[human_encode(r,maps) for r in train]
        hidden_rows=[human_encode(r,maps) for r in test]
        scope="C16-"+str(ix)
        result={}
        for arm in ARM:
            old=dict(maps=[p if arm!="removed" or k!=2 else None for k,p in enumerate(adapters)],
                     scope=scope,version=1)
            with tempfile.TemporaryDirectory(prefix="c16-") as f:
                p,q=Path(f)/"prior.json",Path(f)/"proposal.json"
                src=save(p,old)
                d=one(dict(phase="nominate",arm=arm,rows=public_rows,sha=src["sha"]),p)
                assert d["read_bytes"]==src["size"] and d["bundle"]["maps"]==old["maps"]
                rule=d["bundle"]["rule"]
                export=save(q,d["bundle"])
                proj=(0,1) if rule is None else tuple(rule[1:3])
                calls=[[scope,2,[r[i] for i in proj]] for r in hidden_rows]
                calls.extend([[scope,1,calls[0][2]],["wrong",2,calls[0][2]]])
                ans=one(dict(phase="execute",calls=calls,sha=export["sha"]),q)
                assert ans["answers"][-2:]==["denied","denied"] and ans["read_bytes"]==export["size"]
                assert sha(q.read_bytes())==export["sha"]
            if rule is not None:
                op,i,j,k,c=rule
                semantic=(op in ("xor","sum") and len({i,j,k})==3 and 0<=c<8
                          and all(old["maps"][z] is not None for z in (i,j,k)))
                nominal=[r[k] for r in hidden_rows]
            else:
                semantic=False; nominal=[None]*len(test)
            marks=["refuse" if x is None else "exact" if semantic and x==y else "wrong"
                   for x,y in zip(ans["answers"][:-2],nominal,strict=True)]
            result[arm]=dict(prior=old,prior_meta=src,nomination=d,execute_meta=export,execution=ans,
                             calls=calls,marks=marks)
        worlds[world]=dict(maps=maps,calibrated=calibrated,fits=fitted,scope=scope,split_pair=split,
                           train=train,test=test,public_rows=public_rows,arms=result)
    assert IPC["processes"]==35
    a,b=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=worlds,ipc=IPC,physical=dict(wall_s=time.monotonic()-clock,
         cpu_s=a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime,rss_kib=a.ru_maxrss,child_rss_kib=b.ru_maxrss))).decode())


if __name__=="__main__":
    main()
