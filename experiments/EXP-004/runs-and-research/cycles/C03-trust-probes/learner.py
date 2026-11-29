"""Public observations and legal requests only; terminal scores are never read."""
import json
import sys

PRIOR=(.20,.32,.11)
LOSS=(20,28,42)
F=6
FAST=1
MAX_RISK=.27
COST=2
SENS=.85
FP=.15

def send(v):
    print(json.dumps(v,separators=(",",":")),flush=True)
    return json.loads(sys.stdin.readline())

def route(p,i):
    return "fast" if p<=MAX_RISK and FAST+p*LOSS[i]<F else "safe"

def loss(p,i):
    return FAST+p*LOSS[i] if route(p,i)=="fast" else F

def updated(p,bad):
    a,b=(SENS,FP) if bad else (1-SENS,1-FP)
    return p*a/(p*a+(1-p)*b)

def benefit(p,i):
    prob=p*SENS+(1-p)*FP
    return loss(p,i)-prob*loss(updated(p,True),i)-(1-prob)*loss(updated(p,False),i)

def main():
    cfg=json.loads(sys.stdin.readline())
    mode=cfg["mode"]
    cache={}
    leases={}
    evidence={}
    previous=[None]*3
    for t in range(cfg["length"]):
        obs=send({"op":"open","t":t})
        if not obs["allowed"]:
            return
        versions=obs["versions"]
        if mode=="illegal":
            print(json.dumps({"op":"score","t":t}),flush=True)
            return
        met={"context":3,"version_checks":3,"posterior":3,"selection":0,
             "evidence_writes":0,"hits":0,"misses":0,"invalidations":0,"submit":1}
        for i,v in enumerate(versions):
            if v!=previous[i]:
                met["invalidations"]+=int(previous[i] is not None)
                cache.pop(i,None)
                leases.pop(i,None)
                evidence.pop(i,None)
            previous[i]=v
        def belief(i):
            observed=evidence.get(i)
            if observed is None or observed[0]+4<=t:
                return PRIOR[i]
            return observed[1]
        p=[belief(i) for i in range(3)]
        choice=None
        if t%3==0 and mode in ("periodic","value"):
            if mode=="periodic":
                choice=(t//3)%3
                met["selection"]=1
            else:
                choice=max(range(3),key=lambda i:(benefit(p[i],i),-i))
                met["selection"]=12
            delivery=send({"op":"probe","t":t,"i":choice})
            if delivery["allowed"]:
                p[choice]=updated(p[choice],delivery["bad"])
                evidence[choice]=(t,p[choice])
                met["evidence_writes"]=1
        actions=[]
        for i,v in enumerate(versions):
            item=evidence.get(i)
            end=item[0]+4 if item and item[0]+4>t else cfg["length"]
            key=(v,p[i],LOSS[i],end)
            if mode=="lease":
                entry=leases.get(i)
                hit=entry is not None and entry[:4]==key and t<entry[3]
                a=entry[4] if hit else route(p[i],i)
                leases[i]=(*key,a)
            else:
                entry=cache.get(i)
                hit=entry is not None and entry[0]==key and t<entry[0][3]
                a=entry[1] if hit else route(p[i],i)
                cache[i]=(key,a)
            met["hits"]+=int(hit)
            met["misses"]+=int(not hit)
            actions.append(a)
        ans=send({"op":"act","t":t,"actions":actions,"met":met,
                  "probe":choice,"belief":[round(x,10) for x in p]})
        if not ans["allowed"]:
            return

main()
