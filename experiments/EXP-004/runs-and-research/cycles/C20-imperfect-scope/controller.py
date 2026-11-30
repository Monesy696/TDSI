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
IPC=dict(processes=0,to_child=0,from_child=0)
ARMS=("blind","sampled","verified","fresh")
CORE=list(itertools.product(range(4),repeat=3))
GOALS=[[g,j,(g+j)%4,(g+2*j+1)%4] for g in range(8) for j in range(4)]


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(p,q):
    raw=enc(q);p.write_bytes(raw)
    return dict(sha=sha(raw),size=len(raw))


def one(a,p,answer=None):
    acc=[]
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    def take(x):
        IPC["from_child"]+=len(enc(x))+1
        if set(x)=={"ask"}:
            assert answer and not acc
            r=answer(x["ask"])
            IPC["to_child"]+=len(enc(r))+1
            return r
        acc.append(x)
        return None
    iso.child(a,take,p)
    assert len(acc)==1
    return acc[0]


def chart(g,x):
    r=(int(f"{x:02b}"[::-1],2) if g%2 else x)^((3*g+1)%4)
    return r^(1 if g in (2,6) and x==3 else 0)


def mark(ans, truth):
    return "refuse" if ans is None else "exact" if ans==truth else "wrong"


def run():
    started=time.monotonic()
    raw=gzip.decompress(base64.b64decode(PREV.read_bytes()))
    assert sha(raw)==H
    old=json.loads(raw)["worlds"]["plus-xor"]["arms"]["reuse"]
    assert old["verdict"]==["exact"]*32
    node=old["fit"]["bundle"]
    assert node["rule"][0]=="sum" and node["proposal"][:2]==["u","xor"]
    base,off=node["rule"][-1],node["proposal"][-1]&3
    before=[[(x+y+base)%4 for y in range(4)] for x in range(4)]
    worlds={}
    for name,hidden in (("clean",None),("caught",(2,0)),("missed",(3,3))):
        changed=[[0],[1]]
        tables=[before]
        for ep,affected in enumerate(changed,1):
            tables.append([[(v+ep)%4 if i in affected or (i,j)==hidden else v
                            for j,v in enumerate(row)] for i,row in enumerate(tables[-1])])
        out={}
        for arm in ARMS:
            initial=dict(arm=arm,epoch=0,lower=before,offset=off,charts={},observations=[],certified=[[1]*4 for _ in range(4)])
            state=initial; total=0; seen=set(); epochs=[]; recorded=[]
            with tempfile.TemporaryDirectory(prefix="c20-") as d:
                p,qp=Path(d)/"snapshot.json",Path(d)/"operation.json"
                for ep,table in enumerate(tables):
                    meta=write(p,state)
                    runtime={k:state[k] for k in ("epoch","lower","offset","charts","certified")}
                    bound=write(qp,runtime)
                    r=one(dict(phase="apply",sha=bound["sha"],epoch=ep,routine=CORE,goals=GOALS),qp)
                    core=lambda x,y,z:table[x][y]^z^off
                    assert r["read_bytes"]==bound["size"]
                    core_marks=[mark(v,core(*k)) for v,k in zip(r["core"],CORE,strict=True)]
                    marks=[]
                    for (g,x,y,z),ans in zip(GOALS,r["output"],strict=True):
                        marks.append("refuse" if ans is None else "exact" if
                            g not in (2,6) and ans==chart(g,core(x,y,z)) else "wrong")
                    epochs.append(dict(meta=meta,bound=bound,application=r,marks=marks,core_marks=core_marks,state=state))
                    if ep==2:
                        break
                    spent=0; tick_seen=set(); tape=[]
                    hint=changed[ep]
                    def answer(q):
                        nonlocal spent,total
                        fee=25 if q==["limit"] else 1
                        if spent+fee>24 or total+fee>48:
                            tape.append(dict(q=q,requested=fee,charge=0,phase_spent=spent,cumulative=total))
                            return {"denied":"budget"}
                        assert tuple(q) not in tick_seen
                        tick_seen.add(tuple(q))
                        if q==["receipt"]:
                            val={"valid":True}
                        elif q==["partition"]:
                            assert ("receipt",) in tick_seen
                            val={"reported":hint,"complete":False}
                        elif q[0]=="core" and len(q)==3 and all(type(k)==int and 0<=k<4 for k in q[1:]):
                            val={"value":tables[ep+1][q[1]][q[2]]}
                        elif q[0]=="chart" and len(q)==3 and 0<=q[1]<8 and 0<=q[2]<4:
                            assert tuple(q) not in seen
                            seen.add(tuple(q));val={"value":chart(q[1],q[2])}
                        else:
                            raise ValueError(q)
                        spent+=1;total+=1
                        tape.append(dict(q=q,requested=fee,charge=1,phase_spent=spent,cumulative=total,value=val))
                        return val
                    next_state=one(dict(phase="release",sha=meta["sha"],hint=hint),p,answer)
                    assert spent<=24 and total<=48 and next_state["read_bytes"]==meta["size"]
                    assert next_state["state"]["epoch"]==ep+1
                    assert next_state["new_charts_observations"]>=8 or len(seen)==32
                    assert next_state["core_cost"]+next_state["new_charts_observations"]==spent
                    state=next_state["state"]
                    recorded.append(dict(observed=tape,result=next_state,phase_spent=spent,cumulative=total))
            out[arm]=dict(epochs=epochs,ledgers=recorded,total=total)
        worlds[name]=dict(reported=changed,hidden=hidden,tables=tables,arms=out)
    assert IPC["processes"]==60
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=worlds,source_sha=H,ipc=IPC,routine=CORE,goals=GOALS,
        physical=dict(wall_s=time.monotonic()-started,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                      rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
