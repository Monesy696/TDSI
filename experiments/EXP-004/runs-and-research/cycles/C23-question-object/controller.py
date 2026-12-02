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
ARMS=("object","ordinary","fixed")
IPC=dict(processes=0,to_child=0,from_child=0)
PRIOR="d2bf22555a87534e935899d19721be690bfe50fa1e9a720435043cd816a12262"
def enc(v):
    return json.dumps(v,sort_keys=True,separators=(",",":")).encode()


def write(p,s):
    raw=enc(s)
    p.write_bytes(raw)
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def one(a,doc=None,supply=None):
    outputs=[]
    def answer(msg):
        IPC["from_child"]+=len(enc(msg))+1
        if "ask" in msg:
            assert not outputs and supply is not None and set(msg)=={"ask"}
            reply=supply(msg["ask"])
            IPC["to_child"]+=len(enc(reply))+1
            return reply
        outputs.append(msg)
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    iso.child(a,answer,doc)
    assert len(outputs)==1
    return outputs[0]


def run():
    t=time.monotonic()
    artifact=HERE.parent/"C21-typed-relations/results/primary.json.gz.b64"
    raw=gzip.decompress(base64.b64decode(artifact.read_bytes()))
    assert hashlib.sha256(raw).hexdigest()==PRIOR
    world=json.loads(raw)["worlds"]["alias"]
    fit=world["arms"]["indexed"]["tape"][-1]["fit"]
    base=fit["state"]["base"]; hypotheses=fit["surviving"]
    assert len(hypotheses)==2 and fit["state"]["view"] is None
    # Independent join using legal preexisting arc facts; no target label file mounted.
    def truth_for(t):
        r,d,s,e=t
        left=[(b,a) if d else (a,b) for k,a,b in world["legal_edges"] if k==r]
        right=[(b,a) if e else (a,b) for k,a,b in world["legal_edges"] if k==s]
        return {(x,y) for x,h in left for j,y in right
                if h==j and x%5==0 and h%5 in (1,2) and y%5 in (3,4)}
    first,second=map(truth_for,hypotheses)
    common=[(0,8),(5,13),(10,18),(15,23),(0,13)]
    split=(20,23)
    canary=(5,18)
    goals=[(5*i,5*i+3+j) for i in range(5,16) for j in (0,1)]
    goals +=[(5*i,5*(i-1)+3) for i in range(6,14)]
    assert len(set(goals))==len(goals)==30 and all(c not in goals for c in common+[split,canary])
    assert (split in first)!=(split in second) and not (set(common+[canary]) & (first|second))
    out={}
    for channel in ("split","no-split"):
        menu=common[:4]+([split] if channel=="split" else [common[-1]])
        worlds={}
        for mode in ("law-a","law-b","contradiction","hidden-mismatch"):
            truth=set(first if mode in ("law-a","contradiction") else second)
            if mode=="hidden-mismatch":
                truth.discard(split)
                if split in first:
                    truth.add(split)
            elif mode=="contradiction":
                truth.add(canary)
            arms={}
            for arm in ARMS:
                s=dict(base=base,live=hypotheses,arm=arm,question=None,winner=None)
                ledger=[]; rec=[]
                with tempfile.TemporaryDirectory(prefix="c23-") as d:
                    h,q=Path(d)/"h.json",Path(d)/"o.json"
                    for ph in range(3):
                        before=write(h,s)
                        bind=write(q,{k:s[k] for k in ("base","winner")})
                        leaf=one(dict(phase="apply",sha=bind["sha"],goals=goals),q)
                        marks=["refuse" if v is None else "exact" if v==(g in truth) else "wrong"
                               for v,g in zip(leaf["values"],goals,strict=True)]
                        point=dict(snapshot=before,runtime=bind,output=leaf,marks=marks)
                        if ph==0:
                            plan=one(dict(phase="plan",sha=before["sha"],menu=menu),h)
                            s["question"]=plan["question"]
                            st=write(h,s)
                            chosen=tuple(s["question"]["pair"])
                            assert chosen in menu and len(ledger)==0
                            def supply(x):
                                assert tuple(x)==chosen and len(ledger)==0
                                m=chosen in truth
                                ledger.append(dict(pair=x,member=m,spent=1,kind="challenge"))
                                return dict(member=m)
                            asked=one(dict(phase="ask",sha=st["sha"],menu=menu,
                                           goal=hashlib.sha256(enc(s["question"])).hexdigest()),h,supply)
                            s["live"]=asked["survivors"]
                            point.update(plan=plan,question_snapshot=st,asked=asked)
                        elif ph==1:
                            def check(x):
                                assert tuple(x)==canary and len(ledger)==1
                                m=canary in truth
                                ledger.append(dict(pair=x,member=m,spent=2,kind="audit"))
                                return dict(member=m)
                            result=one(dict(phase="check",sha=before["sha"],pair=canary),h,check)
                            s.update(live=result["survivors"],winner=result["winner"])
                            point.update(check=result)
                        rec.append(point)
                assert len(ledger)==2
                arms[arm]=dict(checkpoints=rec,ledger=ledger)
            worlds[mode]=dict(arms=arms,truth=sorted(truth))
        out[channel]=dict(menu=menu,worlds=worlds)
    assert IPC["processes"]==144
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(archive_sha=PRIOR,goals=goals,canary=canary,split=split,hypotheses=hypotheses,
                     schedules=out,ipc=IPC,physical=dict(wall_s=time.monotonic()-t,cpu_s=p.ru_utime+p.ru_stime+
                     c.ru_utime+c.ru_stime,rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
