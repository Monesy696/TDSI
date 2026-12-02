import base64
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
from oracle import verdict

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
ARMS=("positive","wrong-candidate","wrong-dependency","wrong-version","wrong-origin","budget")
IPC=dict(processes=0,to_child=0,from_child=0)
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
        if "op" in msg:
            assert not outputs and supply is not None
            reply=supply(msg)
            IPC["to_child"]+=len(enc(reply))+1
            return reply
        outputs.append(msg)
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    iso.child(a,answer,doc)
    assert len(outputs)==1
    return outputs[0]


def stamp(x):
    return hashlib.sha256(enc(x)).hexdigest()


class Ledger:
    def __init__(self,cap,prefix=None):
        self.cap=cap
        self.log=list(prefix or [])
        self.total=self.log[-1]["after"] if self.log else 0

    def charge(self,stage,kind,detail=None):
        approved=self.total<self.cap
        self.total+=int(approved)
        self.log.append(dict(stage=stage,kind=kind,detail=detail,requested=1,
                             granted=int(approved),after=self.total))
        return approved

    def must(self,*args):
        assert self.charge(*args)


def physical():
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(wall_s=time.monotonic(),cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss)


def delta(a,b):
    return {k:(b[k]-a[k] if k.endswith("_s") else b[k]) for k in b}


def fixture():
    return sorted([[0,i,10+i] for i in range(8)]+[[1,10+i,20+((3*i+1)%8)] for i in range(8)])


def run():
    t0=physical()
    edges=fixture()
    teacher=[[0,21],[1,21]]
    goals=[[i,z] for i in range(2,6) for z in (20+(3*i+1)%8,20+((3*i+2)%8))]
    assert not set(map(tuple,goals))&set(map(tuple,teacher))
    teacher_values=verdict(edges,teacher,None)[0]
    ver=1; dependency=stamp(edges)
    shared=Ledger(112)
    for row in edges:
        shared.must("source","observe",row)
    base=dict(edges=edges,version=ver,dependency=dependency)
    shared.must("source","save",stamp(base))
    worlds={}
    profile={}
    with tempfile.TemporaryDirectory(prefix="cl0-") as d:
        root=Path(d)
        hide=root/"unmounted-answer.txt"
        hide.write_text("CL0 unmounted oracle marker",encoding="utf-8")
        p,q= root/"base.json", root/"operation.json"
        tok=write(p,base)
        for arm in ARMS:
            start=physical()
            ledger=Ledger(47 if arm=="budget" else 112,shared.log)
            assert p.read_bytes()==enc(base) and tok["sha"]==stamp(base)
            ledger.must("fit","restore",tok["sha"])
            observed=[]
            def allow_fit(req):
                if req["op"]=="cost":
                    assert req["kind"] in ("search","estimate","validate","form")
                    return dict(ok=ledger.charge("fit",req["kind"],req["detail"]))
                assert req["op"]=="teacher" and req["pair"]==teacher[len(observed)]
                if not ledger.charge("fit","teacher",req["pair"]):
                    return dict(denied="budget")
                v=teacher_values[len(observed)]
                observed.append([*req["pair"],v])
                return dict(member=v)
            fit=one(dict(stage="fit",sha=tok["sha"],canary=str(hide),training=teacher),p,allow_fit)
            assert observed==[[*p,v] for p,v in zip(teacher,teacher_values)] and fit["candidate"] is not None
            ability=dict(interface="relation-membership-v1",domain={"source_type":"x","target_type":"y"},
                version=ver,dependency=dependency,contract="typed-directed-exists",source=tok["sha"],
                form=fit["candidate"],evidence=stamp(observed),formation=stamp(fit["traces"]),
                counterexample=next(t for t in fit["traces"] if not t["fit"]))
            good=write(q,dict(edges=edges,ability=ability))
            ledger.must("fit","save",good["sha"])
            ledger.must("release","maintenance",dependency)
            filing=dict(ability)
            if arm=="wrong-origin": filing["source"]="0"*64
            if arm=="wrong-version": filing["version"]=ver+1
            if arm=="wrong-dependency": filing["dependency"]="1"*64
            if arm=="wrong-candidate": filing["form"]=next(t["form"] for t in fit["traces"] if not t["fit"])
            attempts=[]
            rounds=2 if arm in ("wrong-origin","wrong-version","wrong-dependency") else 1
            for step in range(rounds):
                bind=write(q,dict(edges=edges,ability=filing))
                ledger.must("release","restore",bind["sha"])
                ledger.must("release","validate",bind["sha"])
                guard=("source" if filing["source"]!=tok["sha"] else "version" if filing["version"]!=ver else
                       "dependency" if filing["dependency"]!=dependency else None)
                if guard:
                    ledger.must("release","fail",guard)
                    ledger.must("release","revoke",bind["sha"])
                    ledger.must("release","rollback",good["sha"])
                    restored=write(q,dict(edges=edges,ability=ability))
                    assert restored==good
                    attempts.append(dict(bound=bind,manifest=filing,guard=guard,restored=restored))
                    filing=ability
                    continue
                def allow_apply(req):
                    if req["op"]=="feedback":
                        ledger.must("apply","feedback-denial",req["request"])
                        return dict(denied="terminal-feedback")
                    assert req["op"]=="cost" and req["kind"]=="execute"
                    return dict(ok=ledger.charge("apply","execute",req["detail"]))
                applied=one(dict(stage="apply",sha=bind["sha"],canary=str(hide),goals=goals),q,allow_apply)
                if applied["status"]=="issued":
                    for pair in goals:
                        ledger.must("judge","terminal",pair)
                    v,m=verdict(edges,goals,applied["values"])
                    if "wrong" in m:
                        ledger.must("judge","fail","negative-candidate")
                else:
                    assert applied["status"]=="budget"
                    assert not ledger.charge("apply","fail","budget-stop")
                    v,m=None,["refuse"]*len(goals)
                attempts.append(dict(bound=bind,manifest=filing,guard=None,application=applied,
                                     truth=v,marks=m,forced_calibration=arm=="wrong-candidate"))
            worlds[arm]=dict(source=tok,fit=fit,observation=observed,ability=ability,good=good,
                             attempts=attempts,ledger=ledger.log,cap=ledger.cap)
            profile[arm]=delta(start,physical())
    print(enc(dict(facts=edges,teacher=teacher,goals=goals,shared=shared.log,worlds=worlds,ipc=IPC,
                   physical=dict(total=delta(t0,physical()),arms=profile))).decode())


if __name__=="__main__":
    run()
