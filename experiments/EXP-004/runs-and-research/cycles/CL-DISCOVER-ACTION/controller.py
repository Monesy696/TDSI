import functools
import hashlib
import itertools
import json
from pathlib import Path
import resource
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
FIX="1ae94c06818247bdd9e9d4f94a3bfe639a7b931f27c6da783237176e1aa65331"
MODES=("reserve","fixed","greedy","ordinary")

def sha(data): return hashlib.sha256(data).hexdigest()

def guard(record,root):
    nodes=record["nodes"]
    real=set(map(tuple,record["real"]))
    base=set(map(tuple,record["stated"]))
    optional=list(map(tuple,record["optional"]))
    def graph(mask):
        return base|{e for i,e in enumerate(optional) if (mask>>i)&1}
    def metrics(g):
        forward={x:[] for x in nodes}
        for a,b in g: forward[a].append(b)
        def visit(x):
            seen={x}
            todo=[x]
            for at in todo:
                new=set(forward[at])-seen
                seen.update(new)
                todo.extend(new)
            return seen
        reach={x:visit(x) for x in nodes}
        return reach[root],sum(b in reach[a] and a in reach[b]
                              for a,b in itertools.combinations(nodes,2))
    calls=0
    @functools.cache
    def evaluate(mask,cut=None):
        nonlocal calls
        calls+=1
        g=graph(mask)
        if cut is not None: g=g-{cut}
        reach,mutual=metrics(g)
        return sorted(reach),mutual
    def effect(mask,e):
        old,before=evaluate(mask); new,after=evaluate(mask,e)
        return dict(before=before,after=after,preserved=old==new,
                    difference=before-after,protected=len(old))
    refmask=next(i for i in range(16) if graph(i)==real)
    return optional,base,refmask,effect,lambda: calls

class Gate:
    def __init__(self,optional,base,effect,root,world):
        self.optional=optional; self.base=base; self.effect=effect; self.root=root; self.world=world
        self.posterior=list(range(16))
        self.tape=[]; self.spent=0; self.mark=False
    def ask(self,i):
        if self.mark or type(i) is not int or not 0<=i<4 or self.spent>=2 or i in {q["i"] for q in self.tape}:
            return None
        yes=bool(self.world>>i&1)
        self.posterior=[w for w in self.posterior if bool(w>>i&1)==yes]
        self.spent+=1
        self.tape.append(dict(i=i,value=yes,spent=self.spent))
        return {"value":yes}
    def commit(self,cut):
        if cut is None:
            self.mark=True; return dict(status="refused",spent=self.spent)
        edge=tuple(cut)
        if self.mark or self.spent>=3 or edge not in self.base or edge[0]==self.root:
            return dict(status="blocked",spent=self.spent)
        values=[self.effect(w,edge) for w in self.posterior]
        if not all(a["preserved"] and a["difference"]>0 for a in values):
            return dict(status="blocked",spent=self.spent)
        self.mark=True
        self.spent+=1
        return dict(status="applied",spent=self.spent,actual=self.effect(self.world,edge),
                    minimum=min(x["difference"] for x in values))

def world_run(record,root):
    option,base,reference,effect,calls=guard(record,root)
    out={}
    for mode in MODES:
        g=Gate(option,base,effect,root,0); r=[]; compiled=[]; action=None
        def handle(msg):
            nonlocal g,action
            if msg["op"]=="ask":
                reply=g.ask(msg["slot"])
                assert reply is not None
                return reply
            if msg["op"]=="commit":
                assert action is None
                action=dict(cut=msg["cut"],**g.commit(msg["cut"]))
                assert action["status"]!="blocked"
                return None
            if msg["op"]=="done":
                assert g.mark and g.world==len(r) and msg["posterior"]==g.posterior
                assert msg["pay"]==[e["i"] for e in g.tape]
                r.append(dict(world=g.world,action=action,paid=g.tape,**msg))
                g=Gate(option,base,effect,root,len(r))
                action=None
                return None
            if msg["op"]=="compiled":
                compiled.append(msg["work"])
                return None
            raise RuntimeError(msg)
        j={k:record[k] for k in ("nodes","stated","optional")}
        j.update(mode=mode,root=root,rollouts=16)
        iso.child(j,handle)
        assert len(r)==16 and len(compiled)==1
        out[mode]=dict(branches=r,compiled=compiled[0],payload_bytes=len(iso.encoded(j)))
    g=Gate(option,base,effect,root,reference)
    assert g.ask(0) is not None and g.ask(0) is None and g.spent==1
    assert g.ask(1) is not None and g.ask(2) is None and g.spent==2
    bad=next((e for e in sorted(base) if e[0]!=root and
              any(not x["preserved"] or x["difference"]<=0 for x in [effect(w,e) for w in g.posterior])),None)
    assert bad and g.commit(bad)==dict(status="blocked",spent=2)
    return dict(reference=reference,policies=out,evaluator_graphs=calls(),
                negatives=dict(duplicate_blocked=True,cap_blocked=True,bad_action=list(bad),debit=0))

def main():
    t=time.monotonic(); p=time.process_time()
    p0=HERE.parent/"CL-CYCLIC-TRANSFER"/"data"/"partial.json"
    raw=p0.read_bytes(); assert sha(raw)==FIX
    r={root:world_run(d,root) for root,d in json.loads(raw).items()}
    u=resource.getrusage(resource.RUSAGE_CHILDREN)
    print(iso.encoded(dict(fixture=FIX,data=r,physical=dict(wall=time.monotonic()-t,
         parent_cpu=time.process_time()-p,child_cpu=u.ru_utime+u.ru_stime,child_rss=u.ru_maxrss))).decode())

if __name__=="__main__": main()
