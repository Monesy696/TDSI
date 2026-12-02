import functools
import hashlib
import json
import sqlite3
import sys

def dump(x):
    return json.dumps(x,separators=(",",":"),sort_keys=True)

def key(x):
    return hashlib.sha256(dump(x).encode()).hexdigest()

def emit(x):
    print(dump(x),flush=True)

class Backend:
    def __init__(self, rows, engine):
        self.parents={a:p for a,p in rows}
        self.calls=self.steps=self.hook=0
        self.sql=None
        if engine=="sql":
            self.sql=sqlite3.connect(":memory:")
            self.sql.set_progress_handler(self.tick,100)
            self.sql.execute("CREATE TABLE edge(child TEXT,parent TEXT,ord INTEGER,PRIMARY KEY(child,ord)) WITHOUT ROWID")
            self.sql.executemany("INSERT INTO edge VALUES(?,?,?)",
                [(a,p,i) for a,ps in rows for i,p in enumerate(ps)])
    def tick(self):
        self.hook+=1
        return 0
    @functools.lru_cache(None)
    def closure(self,a,first):
        if self.sql is not None:
            q="WITH RECURSIVE r(n) AS (SELECT ? UNION SELECT parent FROM edge JOIN r ON child=n"
            q+=(" WHERE ord=0" if first else "")+") SELECT n FROM r"
            return {row[0] for row in self.sql.execute(q,(a,))}
        work=[a]
        seen=set()
        while work:
            a=work.pop()
            if a in seen: continue
            seen.add(a)
            next_=self.parents[a]
            if first: next_=next_[:1]
            self.steps+=len(next_)
            work.extend(next_)
        return seen
    def lower(self,f,pair):
        self.calls+=1
        a,b=pair
        if f=="reach": return b in self.closure(a,False)
        if f=="reverse": return a in self.closure(b,False)
        if f=="first": return b in self.closure(a,True)
        if f=="direct": return b in self.parents[a]
        if f=="identity": return a==b
        return f=="all"
    def upper(self,g,obj,t):
        a,b,c=t
        l,r=self.lower(obj["form"],(a,c)),self.lower(obj["form"],(b,c))
        return dict(left=l and not r,right=r and not l,xor=l!=r,both=l and r,
                    l=l,r=r,none=False)[g]

LOW=["reach","reverse","first","direct","identity","all","none"]
UP=["left","right","xor","both","l","r","none"]

def pick(forms,pool,fn,limit):
    active=forms[:]
    for _ in range(limit):
        if len(active)<=1: break
        scored=[]
        for pair in pool:
            predictions=[fn(m,pair) for m in active]
            split=min(sum(predictions),len(active)-sum(predictions))
            if split:
                scored.append((-split,key(pair),pair,predictions))
        if not scored: break
        _,_,q,proposals=min(scored)
        emit(dict(op="ask",q=q))
        reply=json.loads(sys.stdin.readline())
        if "value" not in reply: break
        active=[f for f,p in zip(active,proposals) if p==reply["value"]]
    return active[0] if len(active)==1 else None

def main():
    job=json.loads(sys.stdin.readline())
    backend=Backend(job["rows"],job["engine"])
    old=None
    up=None
    if job["restore"]:
        with open("/snapshot.json") as f:
            snap=json.load(f)
        if snap["epoch"]!=job["previous"]:
            raise RuntimeError("unsafe snapshot epoch")
        old,up=snap["old"],snap["up"]
    if job["phase"]=="fit-old":
        f=pick(LOW,job["pool"],backend.lower,5)
        old=None if f is None else dict(form=f,contract="lower/v1",origin=job["version"])
    elif job["phase"]=="fit-up" and old is not None and not job["mask"]:
        f=pick(UP,job["pool"],lambda g,p:backend.upper(g,old,p),5)
        up=None if f is None else dict(form=f,depends=key(old),contract="upper/v1")
    inputs=job.get("inputs",{})
    low=[None if old is None else backend.lower(old["form"],q) for q in inputs.get("low",[])]
    usable=up is not None and old is not None and up["depends"]==key(old) and not job["mask"]
    high=[backend.upper(up["form"],old,q) if usable else None for q in inputs.get("up",[])]
    if job["phase"]=="apply":
        try:
            open("/oracle.json").close()
        except FileNotFoundError:
            canary=True
        else:
            canary=False
        emit(dict(op="forbidden-score"))
    else:
        canary=None
    emit(dict(op="out",old=old,up=up,low=low,high=high,canary=canary,
              input_version=job["version"],cost=dict(calls=backend.calls,
              edges=backend.steps,vm100=backend.hook)))

if __name__=="__main__":
    main()
