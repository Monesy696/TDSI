# Capsule prepends the exact Backend from frozen G01.
import functools
import hashlib
import itertools
import json
import sqlite3
import sys

def enc(o): return json.dumps(o,separators=(",",":"),sort_keys=True).encode()
def sha(o): return hashlib.sha256(enc(o)).hexdigest()
def emit(o): print(enc(o).decode(),flush=True)

H=["mutual","forward","reverse","direct","confirmed_only","possible_assumed","unknown"]

class Ordinary:
    def __init__(self, rows):
        self.n={x:i for i,(x,_) in enumerate(rows)}
        self.d=[(1<<self.n[x])|sum(1<<self.n[y] for y in ys) for x,ys in rows]
        self.work=0
        for k in range(len(rows)):
            m=1<<k
            for i in range(len(rows)):
                self.work+=1
                if self.d[i]&m: self.d[i]|=self.d[k]
    def reach(self,a,b):
        return bool(self.d[self.n[a]]&(1<<self.n[b]))

def tables(job,old):
    def mk(edges):
        d={x:set() for x in job["nodes"]}
        for a,b in edges: d[a].add(b)
        return [[k,sorted(v)] for k,v in sorted(d.items())]
    low=mk(job["stated"])
    high=mk(job["stated"]+job["optional"])
    if job["engine"]=="ordinary":
        l,u=Ordinary(low),Ordinary(high)
        def get(bounds,a,b): return (l if bounds==0 else u).reach(a,b)
        def stats(): return dict(edge_visits=0,bit_checks=l.work+u.work)
    else:
        l,u=Backend(low,"index"),Backend(high,"index")
        def get(bounds,a,b): return (l if bounds==0 else u).lower(old["form"],(a,b))
        def stats(): return dict(edge_visits=l.steps+u.steps,bit_checks=0)
    return get,stats

def classes(form,q,r,edges):
    a,b=q
    if form=="unknown": return "?"
    if form=="direct":
        lo=all(x in edges[0] for x in ((a,b),(b,a)))
        hi=all(x in edges[1] for x in ((a,b),(b,a)))
    elif form=="forward":
        lo,hi=r(0,a,b),r(1,a,b)
    elif form=="reverse":
        lo,hi=r(0,b,a),r(1,b,a)
    else:
        lo=r(0,a,b) and r(0,b,a)
        hi=r(1,a,b) and r(1,b,a)
    if form=="confirmed_only": return "+" if lo else "-"
    if form=="possible_assumed": return "+" if hi else "-"
    return "+" if lo else "?" if hi else "-"

def main():
    job=json.loads(sys.stdin.readline())
    with open("/snapshot.json") as f:
        s=json.load(f)
    old=s["old"]
    assert old["contract"]=="lower/v1" and old["form"] in ("reach","first","direct")
    gold_backend=Backend(job["old_graph"],"index")
    old_actual=[gold_backend.lower(old["form"],q) for q in job["old_queries"]]
    pred=[]
    up=s["upper"]
    count=0
    operation=dict(edge_visits=0,bit_checks=0)
    if job["adapter"]=="import/static/v1" and (up is None or
            (up["binding"]==sha(old) and up["adapter"]==job["adapter"])):
        method,stats=tables(job,old)
        def count_r(i,a,b):
            nonlocal count
            count+=1
            return method(i,a,b)
        d=set(map(tuple,job["stated"]))
        edges=(d,d|set(map(tuple,job["optional"])))
        qpool=list(itertools.permutations(job["nodes"],2))
        if job["phase"]=="fit":
            active=H[:]
            for _ in range(5):
                if len(active)<=1: break
                scores=[]
                for q in qpool:
                    c=[classes(m,q,count_r,edges) for m in active]
                    n=max(c.count(x) for x in c)
                    if n<len(active): scores.append((n,sha(q),q,c))
                if not scores: break
                _,_,q,c=min(scores)
                emit(dict(action="ask",q=q))
                r=json.loads(sys.stdin.readline())["status"]
                active=[m for m,guess in zip(active,c) if guess==r]
            if len(active)==1:
                up=dict(form=active[0],binding=sha(old),adapter=job["adapter"])
        else:
            if up is not None:
                f="confirmed_only" if job["engine"]=="closed" else up["form"]
                pred=[classes(f,q,count_r,edges) for q in qpool]
            else: pred=[None]*len(qpool)
        operation=stats()
    elif job["phase"]=="apply":
        pred=[None]*(len(job["nodes"])*(len(job["nodes"])-1))
    if job["phase"]=="apply":
        emit(dict(action="verdict"))
    emit(dict(action="out",upper=up,old_actual=old_actual,pred=pred,
              work=dict(**operation,reach_calls=count,old_edges=gold_backend.steps)))

if __name__=="__main__": main()
