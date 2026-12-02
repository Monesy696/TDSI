import hashlib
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
ARMS=("indexed","ordinary","inline","no-base")
IPC=dict(processes=0,to_child=0,from_child=0)
NAMES=("chain","converge","alias","context")
TRAIN=[[(5*i,5*i+3+j) for i in range(k,k+2) for j in range(2)] for k in (0,2)]
TERM=[(5*i,5*i+3+j) for i in range(4,16) for j in range(2)]
TERM+=[(5*i,5*(i-1)+3) for i in range(5,13)]


def enc(v):
    return json.dumps(v,sort_keys=True,separators=(",",":")).encode()


def write(p,s):
    raw=enc(s)
    p.write_bytes(raw)
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def one(a,doc=None):
    outputs=[]
    def answer(msg):
        IPC["from_child"]+=len(enc(msg))+1
        outputs.append(msg)
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    iso.child(a,answer,doc)
    assert len(outputs)==1
    return outputs[0]


def factory(name):
    edges=[]; truth=set(); witnesses={}
    for i in range(16):
        x=5*i
        L=(i*i+3*i+2)//2%2
        R=L^(i>=2 and (name!="alias" or i>=4))
        left,right=x+3+L,x+3+R
        # Assign bridge role via a fixed node-ID permutation to avoid ID-as-rule shortcuts.
        mid0,mid1=((x+2,x+1) if i%3 else (x+1,x+2))
        edges.extend(((0,x,mid0),(1,mid0,left),(2,x,mid1),(3,right,mid1)))
        pick=(name=="converge" or (name=="context" and i%2==1))
        key=(x,right if pick else left)
        truth.add(key)
        witnesses[key]=mid1 if pick else mid0
    return sorted(edges),truth,witnesses


def verdict(r,key,truth,witnesses):
    if r is None:
        return "refuse"
    if key in truth:
        return "exact" if r==[True,witnesses[key]] else "wrong"
    return "exact" if r==[False,None] else "wrong"


def run():
    start=time.monotonic()
    out={}
    for name in NAMES:
        edges,truth,witnesses=factory(name)
        assert len(edges)==64 and len(TERM)==32 and len(set(TERM))==32
        assert not set(TERM).intersection(q for row in TRAIN for q in row)
        worlds={}
        for arm in ARMS:
            base=[] if arm=="no-base" else edges
            st=one(dict(phase="build",arm=arm,legal_edges=base))
            trajectory=dict(build=st,epochs=[],tape=[],debits=[])
            cumulative=0
            def debit(kind,count,phase):
                nonlocal cumulative
                assert (kind=="base" and count in (0,64) and phase==0) or (
                        kind=="label" and count==4 and phase in (1,2))
                assert cumulative+count<=(8 if arm=="no-base" else 72)
                cumulative+=count
                trajectory["debits"].append(dict(kind=kind,phase=phase,charged=count,total=cumulative))
            debit("base",len(base),0)
            state=st["state"]
            with tempfile.TemporaryDirectory(prefix="c21-") as d:
                p,op=Path(d)/"history.json",Path(d)/"operation.json"
                for eph in range(3):
                    h=write(p,state)
                    bind=write(op,{k:state[k] for k in ("base","arm","epoch","view")})
                    terminal=one(dict(phase="apply",sha=bind["sha"],epoch=eph,pairs=TERM+[(0,1)]),op)
                    assert len(terminal["result"])==33 and terminal["result"][-1] is None
                    measure=[verdict(r,q,truth,witnesses) for r,q in zip(terminal["result"][:-1],TERM,strict=True)]
                    trajectory["epochs"].append(dict(history=h,operation=bind,terminal=terminal,verdicts=measure))
                    if eph==2: break
                    legal=[[*q,q in truth] for q in TRAIN[eph]]
                    debit("label",len(legal),eph+1)
                    updated=one(dict(phase="fit",sha=h["sha"],epoch=eph+1,legal_labels=legal),p)
                    trajectory["tape"].append(dict(legal_labels=legal,fit=updated))
                    state=updated["state"]
            worlds[arm]=trajectory
        out[name]=dict(legal_edges=edges,truth=[[*k,witnesses[k]] for k in sorted(truth)],arms=worlds)
    assert IPC["processes"]==96
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=out,ipc=IPC,terminal=TERM,
        physical=dict(wall_s=time.monotonic()-start,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
          rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
