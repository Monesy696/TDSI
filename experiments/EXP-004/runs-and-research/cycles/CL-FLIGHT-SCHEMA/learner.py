import collections
import hashlib
import itertools
import json
import sys

def enc(x): return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def dig(x): return hashlib.sha256(enc(x)).hexdigest()
def emit(x): print(enc(x).decode(),flush=True)
def rowkey(r, cols): return tuple(r[i] for i in cols)
def typed(r):
    return [next((type(x).__name__ for x in col if x is not None),"NoneType")
            for col in zip(*r)][1:]

class Engine:
    def __init__(self,targets):
        self.t=targets
        self.idx={}
        self.work=collections.Counter()
    def index(self,name,rhs,strict=True):
        key=(name,tuple(rhs),strict)
        if key not in self.idx:
            items={}
            valid=True
            for row in self.t[name]:
                self.work["index_rows"]+=1
                k=rowkey(row,rhs)
                if None in k or k in items:
                    valid=False
                if None not in k:
                    items.setdefault(k,row[0])
            self.idx[key]=None if strict and not valid else items
        return self.idx[key]
    def discover(self,source,name):
        st=typed(source); tt=typed(self.t[name])
        candidates=[]
        keys=[]
        for width in (1,2):
            for rc in itertools.combinations(range(1,1+len(tt)),width):
                if any(set(a)<set(rc) for a in keys): continue
                ix=self.index(name,rc)
                if ix is None: continue
                keys.append(rc)
                for lc in itertools.permutations(range(1,1+len(st)),width):
                    if [st[i-1] for i in lc]!=[tt[j-1] for j in rc]: continue
                    self.work["candidate_comparisons"]+=1
                    hits=sum(rowkey(row,lc) in ix for row in source)
                    self.work["training_rows"]+=len(source)
                    if hits*5>=len(source)*3:
                        candidates.append(((hits,-width),[list(lc),list(rc)]))
        if not candidates: return []
        v=max(z[0] for z in candidates)
        return sorted(c[1] for c in candidates if c[0]==v)
    def predict(self,r,name,h,strict=True):
        self.work["calls"]+=1
        l,rc=h
        return self.index(name,rc,strict).get(rowkey(r,l))

def main():
    j=json.loads(sys.stdin.readline())
    mode=j["mode"]
    release=j["release"]
    engine=Engine(j["targets"])
    if j["restoring"]:
        with open("/snapshot.json") as f: state=json.load(f)
    else: state=dict(rel={},fork=[],generation=0)
    fit=j["rows"]
    hist={}
    if j["phase"]=="fit":
        for name in j["learn"]:
            top=engine.discover(fit,name)
            ledger=[]
            for _ in range(2):
                if not top: break
                menu=[]
                for row in fit:
                    if row[0] in ledger: continue
                    pred=[engine.predict(row,name,h) for h in top]
                    menu.append((-len(set(pred)),dig(row[0]),row[0],pred))
                _,_,ri,pred=min(menu)
                emit(dict(op="ask",target=name,subject=ri))
                gold=json.loads(sys.stdin.readline())["reference"]
                ledger.append(ri)
                top=[h for h,p in zip(top,pred) if p==gold]
            emit(dict(op="over",target=name,cost=10))
            rel=dict(variants=top,origin=release,evidence=ledger,source=j["source"],target=name)
            state["rel"][name]=rel
        state["generation"]=release
        ids=sorted(k for k,v in state["rel"].items() if v["variants"])
        state["fork"]=[dict(left=a,right=b,roots=[dig(state["rel"][a]),dig(state["rel"][b])])
                       for a,b in itertools.combinations(ids,2)]
    else:
        joined={}
        basis=state["rel"]
        names=j["targets"]
        for name in names:
            if name not in basis:
                joined[name]=["refuse"]*len(fit)
                continue
            rel=basis[name]
            variants=rel["variants"]
            if mode=="ordinary":
                variants=engine.discover(j["profile"],name)
            elif mode=="stale" and name==j["stale_target"]:
                variants=[j["stale_variant"]] if j["stale_variant"] in variants else []
            valid=[h for h in variants if mode=="stale" or engine.index(name,h[1]) is not None]
            hist[name]=dict(available=variants,valid=valid)
            joined[name]=[]
            for row in fit:
                predictions={engine.predict(row,name,h,strict=mode!="stale") for h in valid}
                joined[name].append(next(iter(predictions)) if len(predictions)==1 else "refuse")
        forks={}
        for f in state["fork"]:
            ap,bp=f["left"],f["right"]
            if ap not in joined or bp not in joined: continue
            a,b=joined[ap],joined[bp]
            valid=f["roots"]==[dig(basis[ap]),dig(basis[bp])] and "refuse" not in a+b
            cache=collections.defaultdict(set)
            if valid:
                for left,right in zip(a,b):
                    engine.work["composition_rows"]+=1
                    if left is not None and right is not None: cache[left].add(right)
            forks[ap+":"+bp]=[sorted(cache[x]) if valid else "refuse" for x in j["anchor"]]
        emit(dict(op="verdict"))
        emit(dict(op="records",joined=joined,forks=forks))
    emit(dict(op="out",state=state,work=dict(engine.work),validation=hist))

if __name__=="__main__": main()
