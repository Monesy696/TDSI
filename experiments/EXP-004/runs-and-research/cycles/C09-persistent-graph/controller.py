"""Query firewall + independent terminal testing; no feedback to learner."""
import hashlib
import json
from pathlib import Path
import random
import resource
import sys
import time

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=here
SEEDS=range(6601,6605)
ARMS=("quotient","ordinary_scc","hash")


def world(seed):
    r=random.Random(seed)
    raw=list(range(20))
    r.shuffle(raw)
    links={(a,g):r.sample(range(5),5) for a in (1,2) for g in range(4)}
    arr={(raw[5*g+i],0):raw[5*g+(i+1)%5] for g in range(4) for i in range(5)}
    arr.update({(raw[5*g+i],a):raw[5*(g^a)+links[a,g][i]] for a in (1,2) for g in range(4) for i in range(5)})
    return arr


class Gate:
    def __init__(self,arr):
        self.arr=arr
        self.spent=set()
        self.log=[]

    def ask(self,x,a,stage):
        if not (type(x) is type(a) is int and 0<=x<20 and 0<=a<=stage<=2):
            raise ValueError("scope")
        if (x,a) in self.spent:
            raise ValueError("duplicate")
        if len(self.log)>=(20,24,28)[stage]:
            raise ValueError("budget")
        self.spent.add((x,a))
        y=self.arr[x,a]
        self.log.append([x,a,y])
        return y


def pairs(seed):
    return sorted(((s,g) for s in range(20) for g in range(20) if s!=g),
                  key=lambda p:hashlib.sha256(f"eval-v1:{seed}:{p[0]}:{p[1]}".encode()).digest())[:32]


def score(artifact,a,ps,known):
    result={}
    assert set(artifact)=={str(i) for i in range(20)}
    for s,g in ps:
        plan=artifact[str(s)].get(str(g))
        if plan is None:
            result[f"{s}:{g}"]="refused"
            continue
        assert type(plan) is str and len(plan)<=6 and set(plan)<=set("012")
        p=s
        good=True
        for k in map(int,plan):
            if (p,k) not in known:
                good=False
            p=a[p,k]
        result[f"{s}:{g}"]="valid" if p==g and good else "wrong"
    return result


def main():
    assert len(sys.argv)==1
    start=time.monotonic()
    out={}
    negatives=[]
    for seed in SEEDS:
        a=world(seed)
        ps=pairs(seed)
        out[seed]={}
        for arm in ARMS:
            gate=Gate(a)
            stages=[]
            snap=[]
            for stage in range(3):
                end=[]
                def handle(msg):
                    if "probe" in msg:
                        assert not end and set(msg)=={"probe"}
                        x,k=msg["probe"]
                        return {"observation":gate.ask(x,k,stage)}
                    assert not end and set(msg)=={"snapshot","policy","groups"}
                    end.append(msg)
                iso.child(dict(arm=arm,stage=stage,state=snap),handle)
                assert len(gate.log)==(20,24,28)[stage] and len(end)==1
                x=end[0]
                assert x["snapshot"]==gate.log and len(x["groups"])==20
                x["checkpoint_score"]=score(x["policy"],a,ps,gate.spent)
                stages.append(x)
                snap=x["snapshot"]
                if (seed,arm,stage)==(6601,"quotient",0):
                    for u,v,reason in [(0,1,"scope"),(0,0,"duplicate"),(-1,0,"scope")]:
                        before=gate.log[:]
                        try:
                            gate.ask(u,v,stage)
                        except ValueError as e:
                            assert str(e)==reason and gate.log==before
                            negatives.append(reason)
                        else:
                            raise AssertionError("negative accepted")
            if (seed,arm)==(6601,"quotient"):
                try:
                    gate.ask(next(x for x in range(20) if (x,2) not in gate.spent),2,2)
                except ValueError as e:
                    assert str(e)=="budget"
                    negatives.append("budget")
                else:
                    raise AssertionError("cross-stage cap not enforced")
            out[seed][arm]=stages
    sr,ch=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    result=dict(instances=out,rejected=negatives,paid_observations=4*3*28,
                physical=dict(wall_s=time.monotonic()-start,cpu_s=sr.ru_utime+sr.ru_stime+ch.ru_utime+ch.ru_stime,
                parent_peak_kib=sr.ru_maxrss,child_peak_kib=ch.ru_maxrss))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
