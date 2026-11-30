import base64
import gzip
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
ARMS=("reuse","fused","joint","denied")
IPC=dict(processes=0,to_child=0,from_child=0)
CONFIG=(("forward","chain"),("reverse","converge"),("alias","chain"),("mix","converge"))
PRIOR="d2bf22555a87534e935899d19721be690bfe50fa1e9a720435043cd816a12262"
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


def prepare(name,prior):
    old=prior["arms"]["indexed"]
    fitted=old["tape"][-1]["fit"]["state"]
    assert old["epochs"][-1]["verdicts"]==["exact"]*32
    assert fitted["view"] is not None and fitted["epoch"]==2
    ports={x:(h,y) for x,y,h in prior["truth"]}
    alt=lambda i: 10*i+7-ports[5*i][1]
    links=[]
    labels=[[],[]]; goals=[]; truth={}
    for i in range(16):
        x=5*i
        h,port=ports[x]
        u=alt((i+1)%16)
        v=alt((i+2)%16)
        w=alt((i+3)%16)
        symmetric=i<2 or (name=="alias" and i<4)
        links.extend([(port,u),(u if symmetric else v,port),(alt(i),w),(w,alt(i))])
        reverse=(name=="reverse" or (name=="mix" and i%2==1))
        truth[x,u if not reverse or symmetric else v]=[h,port]
        if i<4:
            labels[i//2]+= [(x,u),(x,v)]
        else:
            goals+= [(x,u),(x,v)]
            if i<12:
                goals.append((x,ports[5*((i+5)%16)][1]))
    return fitted,sorted(set(links)),labels,goals,truth


def run():
    ts=time.monotonic()
    raw=gzip.decompress(base64.b64decode((HERE.parent/"C21-typed-relations/results/primary.json.gz.b64").read_bytes()))
    assert hashlib.sha256(raw).hexdigest()==PRIOR
    previous=json.loads(raw)["worlds"]
    out={}
    for name,source in CONFIG:
        old,links,labels,goals,truth=prepare(name,previous[source])
        assert len(links)==64 and len(set(goals))==len(goals)==32 and all(not set(goals)&set(x) for x in labels)
        arms={}
        for arm in ARMS:
            built=one(dict(phase="build",arm=arm,prior_index=old["base"],links=links,
                           old_view=old["view"] if arm in ("reuse","fused") else None))
            st=built["state"]
            tape=[]
            epochs=[]
            credits=64
            debits=[credits]
            with tempfile.TemporaryDirectory(prefix="c22-") as d:
                p,q=Path(d)/"h.json",Path(d)/"o.json"
                for ep in range(3):
                    h=write(p,st)
                    bind=write(q,{k:st[k] for k in ("arm","base","link","epoch","upper")})
                    endpoint=one(dict(phase="apply",sha=bind["sha"],epoch=ep,queries=goals+[(0,1)]),q)
                    assert len(endpoint["output"])==33 and endpoint["output"][-1] is None
                    marks=[]
                    for key,v in zip(goals,endpoint["output"][:-1],strict=True):
                        expected=[key in truth,truth.get(key)]
                        marks.append("refuse" if v is None else "exact" if v==expected else "wrong")
                    epochs.append(dict(history=h,operation=bind,application=endpoint,marks=marks))
                    if ep==2: break
                    asked=[[*k,k in truth] for k in labels[ep]]
                    credits+=len(asked)
                    assert len(asked)==4 and credits==64+4*(ep+1)<=72
                    debits.append(credits)
                    fit=one(dict(phase="learn",sha=h["sha"],epoch=ep+1,labels=asked),p)
                    st=fit["state"]
                    tape.append(dict(labels=asked,fit=fit))
            arms[arm]=dict(build=built,epochs=epochs,tape=tape,credits=debits)
        out[name]=dict(archive=source,old_rule=old["view"],old_fact_rows=previous[source]["legal_edges"],
                       old_ports=previous[source]["truth"],links=links,goals=goals,
                       terminal_truth=[[*k,v] for k,v in sorted(truth.items())],arms=arms)
    assert IPC["processes"]==96
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=out,prior_sha=PRIOR,ipc=IPC,
        physical=dict(wall_s=time.monotonic()-ts,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                      rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
