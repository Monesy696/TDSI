import functools
import hashlib
import json
import sys
from fractions import Fraction

def enc(o): return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def h(o): return hashlib.sha256(enc(o)).hexdigest()
def emit(o): print(enc(o).decode(),flush=True)

def connections(nodes,edges,root):
    ids={k:i for i,k in enumerate(nodes)}
    out=[1<<i for i in range(len(nodes))]
    for a,b in edges: out[ids[a]]|=1<<ids[b]
    for k in range(len(out)):
        for i in range(len(out)):
            if out[i]&(1<<k): out[i]|=out[k]
    total=sum(1 for i,x in enumerate(out) for j in range(i+1,len(out))
              if x&(1<<j) and out[j]&(1<<i))
    return out[ids[root]],total

def table(j):
    n=j["nodes"]; r=j["root"]
    base=set(map(tuple,j["stated"])); opt=list(map(tuple,j["optional"]))
    acts=sorted((e for e in base if e[0]!=r),key=h)
    t=[]
    for k in range(1<<len(opt)):
        g=base|{e for i,e in enumerate(opt) if k>>i&1}
        rr,bb=connections(n,g,r)
        result=[]
        for cut in acts:
            x,y=connections(n,g-{cut},r)
            result.append(bb-y if x==rr and bb>y else 0)
        t.append(result)
    return acts,t

def main():
    j=json.loads(sys.stdin.readline())
    acts,t=table(j)
    n=len(j["optional"])
    worlds=tuple(range(1<<n))
    planning=0
    @functools.cache
    def best(worlds):
        nonlocal planning
        choices=[(Fraction(0),None)]
        for a,e in enumerate(acts):
            vals=[t[w][a] for w in worlds]
            planning+=len(vals)
            if min(vals)>0: choices.append((Fraction(sum(vals),len(vals)),a))
        return max(choices,key=lambda q:(q[0],-(q[1]+1) if q[1] is not None else 0))
    def groups(worlds,i):
        return tuple(tuple(w for w in worlds if bool(w>>i&1)==b) for b in (False,True))
    order=sorted(range(n),key=lambda i:h(j["optional"][i]))
    @functools.cache
    def plan(worlds,depth):
        cur,_=best(worlds)
        next_=None
        if depth:
            for i in order:
                a,b=groups(worlds,i)
                if not a or not b: continue
                v=(len(a)*plan(a,depth-1)[0]+len(b)*plan(b,depth-1)[0])/len(worlds)
                if v>cur:
                    cur,next_=v,i
        return cur,next_
    for _ in range(j["rollouts"]):
        worlds=tuple(range(1<<n))
        before=planning
        leg=[]
        for left in (2,1):
            mode=j["mode"]
            if mode=="reserve": break
            if mode=="fixed": sel=next(i for i in order if i not in leg)
            else: sel=plan(worlds,left if mode=="ordinary" else 1)[1]
            if sel is None: break
            leg.append(sel)
            emit(dict(op="ask",slot=sel))
            label=json.loads(sys.stdin.readline())["value"]
            worlds=groups(worlds,sel)[label]
        mu,cut=best(worlds)
        emit(dict(op="commit",cut=None if cut is None else acts[cut]))
        emit(dict(op="done",posterior=list(worlds),pay=leg,mean=str(mu),
                  costs=dict(planning_reads=planning-before,cached_planning=True),
                  certificate=h(dict(acts=acts,table=t))))
    emit(dict(op="compiled",work=dict(planning_reads=planning, counterfactual_graphs=len(t)*(len(acts)+1))))


if __name__=="__main__": main()
