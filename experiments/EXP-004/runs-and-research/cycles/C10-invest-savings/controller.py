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
ARM=("dependency","save_only","ordinary","fresh")


def create(i):
    r=random.Random(i)
    ids=list(range(20))
    r.shuffle(ids)
    edges={(x,0):ids[5*(p//5)+(p+1)%5] for p,x in enumerate(ids)}
    for a in (1,2):
        for g in range(4):
            pd=r.sample(range(5),5)
            for k in range(5):
                edges[ids[5*g+k],a]=ids[5*(g^a)+pd[k]]
    routine=sorted(ids,key=lambda x:hashlib.sha256(f"routine:{i}:{x}".encode()).digest())[:8]
    x,y=next((x,y) for x in routine for y in routine if x<y and ids.index(x)//5==ids.index(y)//5)
    final=edges.copy()
    final[x,0],final[y,0]=final[y,0],final[x,0]
    targets=sorted(((a,b) for a in ids for b in ids if a!=b),
                   key=lambda t:hashlib.sha256(f"target:{i}:{t}".encode()).digest())[:32]
    return routine,(x,y),(edges,edges,final),targets


class Controller:
    def __init__(self,routine,drift,truth):
        self.routine=routine
        self.drift=drift
        self.truth=truth
        self.known={}
        self.spent=0
        self.reset(0)

    def reset(self,t):
        self.t=t
        self.events=[]
        self.local=0
        self.done=set()
        self.ep=[int(t==2 and x in self.drift) for x in range(20)]

    def route(self,key,row):
        if key=="use":
            x,v,y=row
            if not self.t or x not in self.routine or (x,0) in self.done or \
               not 0<=x<20 or v!=self.ep[x] or self.known.get((x,0))!=(v,y):
                raise ValueError("scope")
            self.done.add((x,0))
            self.events.append(["use",x,0,v,y])
            return y
        x,a=row
        if type(x) is not int or type(a) is not int or not 0<=x<20:
            raise ValueError("scope")
        if self.local>=(20,10,10)[self.t] or self.spent>=40:
            raise ValueError("budget")
        if not ((self.t==0 and a==0) or
                (self.t and ((a==0 and x in self.routine) or
                (a==self.t and all((j,0) in self.done for j in self.routine))))):
            raise ValueError("scope")
        if (x,a) in self.done:
            raise ValueError("duplicate")
        if self.t and a==self.t and sum(e[0]=="read" and e[2]==a for e in self.events)>=8:
            raise ValueError("exploration cap")
        self.done.add((x,a))
        v=self.ep[x] if a==0 else 0
        y=self.truth[self.t][x,a]
        self.local+=1
        self.spent+=1
        self.known[x,a]=(v,y)
        self.events.append(["read",x,a,v,y])
        return y


def judge(policy,truth,known,ep,pairs):
    status={}
    for s,g in pairs:
        key=f"{s}:{g}"
        plan=policy[str(s)].get(str(g))
        if plan is None:
            status[key]="refused"
            continue
        p=s
        valid=bool(plan) and len(plan)<=6 and set(plan)<=set("012")
        if valid:
            for a in map(int,plan):
                obs=known.get((p,a))
                y=truth[p,a]
                valid &= obs==((ep[p] if a==0 else 0),y)
                p=y
        status[key]="valid" if valid and p==g else "wrong"
    return status


def main():
    start=time.monotonic()
    worlds={}
    negative=[]
    for id in range(7611,7617):
        routine,drift,truth,pairs=create(id)
        worlds[id]={}
        for arm in ARM:
            c=Controller(routine,drift,truth)
            snap=[]
            rows=[]
            for t in range(3):
                c.reset(t)
                if (id,arm,t)==(7611,"dependency",2):
                    x=drift[0]
                    bad=[x,*c.known[x,0]]
                    try:
                        c.route("use",bad)
                    except ValueError as e:
                        assert str(e)=="scope" and not c.events
                        negative.append("stale denied")
                    else:
                        raise AssertionError("unauthorized reuse")
                result=[]
                def handle(msg):
                    assert not result
                    if set(msg) in ({"use"},{"read"}):
                        k=next(iter(msg))
                        return {"y":c.route(k,msg[k])}
                    assert set(msg)=={"snapshot","policy"}
                    result.append(msg)
                iso.child(dict(arm=arm,stage=t,state=snap,epochs=c.ep,routine=routine),handle)
                assert len(result)==1
                z=result[0]
                assert z["snapshot"]==[[x,a,v,y] for (x,a),(v,y) in sorted(c.known.items())]
                if t:
                    assert all((j,0) in c.done for j in routine)
                    assert sum(e[2]==t for e in c.events)>=2
                z["score"]=judge(z["policy"],truth[t],c.known,c.ep,pairs)
                z["epoch"]=c.ep
                z["events"]=c.events
                z["paid_stage"]=c.local
                z["paid_total"]=c.spent
                rows.append(z)
                snap=z["snapshot"]
            worlds[id][arm]=rows
    a,b=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(json.dumps(dict(worlds=worlds,negative=negative,physical=dict(
        wall_s=time.monotonic()-start,cpu_s=a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime,
        rss_kib=a.ru_maxrss,child_rss_kib=b.ru_maxrss)),sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
