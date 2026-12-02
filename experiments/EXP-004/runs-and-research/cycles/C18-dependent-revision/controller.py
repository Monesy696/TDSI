import base64
import gzip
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
PREV=HERE.parent/"C17-derived-interface"/"results"/"primary.json.gz.b64"
H="118de38b3f1f2a237980bc788c5ad768c3090794954e097395c06ddd7856549a"
ARMS=("semantic","ordinary","conservative","stale")
KINDS=("full","low","independent")
IDS=list(itertools.product(KINDS,range(8),range(8),range(8)))
IPC=dict(processes=0,to_child=0,from_child=0)


def enc(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def seal(path,o):
    raw=enc(o); path.write_bytes(raw)
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def one(a,p):
    acc=[]
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    def push(m):
        IPC["from_child"]+=len(enc(m))+1
        acc.append(m)
    iso.child(a,push,p)
    assert len(acc)==1
    return acc[0]


def independent(f,x,y,k):
    if f=="sum":
        return (x+y+k)&7
    return sum(2**bit*((x//2**bit+y//2**bit+k//2**bit)%2) for bit in range(3))


def main():
    t=time.monotonic()
    z=gzip.decompress(base64.b64decode(PREV.read_bytes()))
    assert hashlib.sha256(z).hexdigest()==H
    prev=json.loads(z)["worlds"]["plus-xor"]["arms"]["reuse"]
    assert prev["verdict"]==["exact"]*32
    lower,upper=(prev["fit"]["bundle"][k] for k in ("rule","proposal"))
    assert lower[0]=="sum" and upper[:2]==["u","xor"]
    data={}
    for tag,mask in (("high",4),("low",1)):
        scope="C18-"+tag
        f,_,_,_,k=lower
        old=[independent(f,0,y,k) for y in range(8)]
        new=[u^mask for u in old]
        proofs=[[(u%2)==(v%2)] for u,v in zip(old,new,strict=True)]
        new_rows=[[y,v] for y,v in enumerate(new)]
        expected={}
        for epoch in range(3):
            truth=[]
            _,g,j=upper
            for label,x,y,z0 in IDS:
                if label=="independent":
                    truth.append((y+z0)%8);continue
                v=new[y] if epoch>0 and x==0 else independent(f,x,y,k)
                o=independent(g,v,z0,j)
                truth.append(o if label=="full" else o%2)
            expected[epoch]=truth
        got={}
        for arm in ARMS:
            with tempfile.TemporaryDirectory(prefix="c18-") as d:
                s0=dict(scope=scope,epoch=0,lower=lower,upper=upper,arm=arm,
                        affected_x=None,keep_low=[],patch=None)
                p=Path(d)/"state.json"
                node=s0
                record=dict(states=[],applications=[],transitions=[])
                for epoch in range(3):
                    c=seal(p,node)
                    call=[[scope,epoch,k0,x,y,z0] for k0,x,y,z0 in IDS]
                    call.extend([[scope,epoch-1,*IDS[0]],["wrong",epoch,*IDS[0]]])
                    actual=one(dict(phase="apply",sha=c["sha"],requests=call),p)
                    assert actual["read_bytes"]==c["size"] and actual["answers"][-2:]==["denied"]*2
                    assert len(actual["answers"])==len(call)
                    statuses=["refuse" if v is None else "exact" if v==w else "wrong"
                              for v,w in zip(actual["answers"][:-2],expected[epoch],strict=True)]
                    record["states"].append(dict(state=node,meta=c))
                    record["applications"].append(dict(actual=actual,status=statuses))
                    if epoch==0:
                        h=one(dict(phase="certify",sha=c["sha"],epoch=1,affected_x=0,equivalence=proofs),p)
                    elif epoch==1:
                        h=one(dict(phase="repair",sha=c["sha"],epoch=2,new_lower=new_rows),p)
                    else:
                        continue
                    assert h["read_bytes"]==c["size"] and h["state"]["epoch"]==epoch+1
                    assert h["state"]["lower"]==lower and h["state"]["upper"]==upper
                    record["transitions"].append(h)
                    node=h["state"]
            got[arm]=record
        data[tag]=dict(mask=mask,scope=scope,lower=lower,upper=upper,old=old,observed=new_rows,
                       equality=proofs,reference=expected,arms=got)
    assert IPC["processes"]==40
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=data,source_sha=H,ipc=IPC,
        physical=dict(wall_s=time.monotonic()-t,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                      rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    main()
