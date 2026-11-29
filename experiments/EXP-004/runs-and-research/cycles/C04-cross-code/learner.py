"""Finite contract induction and cross-representation operation transfer."""
import json
import sys
from collections import deque
import hashlib

def msg(x,reply=True):
    print(json.dumps(x,separators=(",",":")),flush=True)
    if reply:
        return json.loads(sys.stdin.readline())

def pay(k,n):
    if n and not msg({"op":"charge","k":k,"n":n})["ok"]:
        raise StopIteration

def train(g,mark,targets):
    n=len(mark)
    pay("source_signatures",3*n)
    signatures=[(mark[i],mark[g["a"][i]],mark[g["a"][g["a"][i]]]) for i in range(n)]
    unique=sorted(set(signatures))
    c=[unique.index(s) for s in signatures]
    pay("source_grouping",n*len(unique))
    rows=[{} for _ in unique]
    for i,j in enumerate(c):
        pay("source_certify",4)
        r={"marker":mark[i],"a":c[g["a"][i]],"r":c[targets[i]]}
        if (rows[j] and rows[j]!=r) or c[g["n"][i]]!=j:
            return None
        rows[j]=r
    return {"table":rows,"source_map":c}

def offsets(n,edges,k):
    neighbors=[[] for _ in range(n)]
    pay("edge_build",2*len(edges))
    for a,b,step in edges:
        neighbors[a].append((b,step))
        neighbors[b].append((a,-step))
    found=[None]*n
    found[0]=0
    q=deque([0])
    while q:
        a=q.popleft()
        for b,step in neighbors[a]:
            pay("constraint",1)
            v=(found[a]+step)%k
            if found[b] is None:
                found[b]=v
                q.append(b)
            elif v!=found[b]:
                return None
    return found if None not in found else None

def quotient(g,k):
    n=len(g["a"])
    parents=list(range(n))
    def root(i):
        pay("union_root",1)
        while i!=parents[i]:
            i=parents[i]
            pay("union_root",1)
        return i
    for i,j in enumerate(g["n"]):
        parents[root(i)]=root(j)
    r=[root(i) for i in range(n)]
    groups={name:i for i,name in enumerate(sorted(set(r)))}
    pay("class_index",n+len(groups))
    if len(groups)!=k:
        return None,"partition-size"
    cls=[groups[i] for i in r]
    successor={}
    for i,j in enumerate(g["a"]):
        s,t=cls[i],cls[j]
        pay("quotient_edges",1)
        if s in successor and successor[s]!=t:
            return None,"inconsistent-transition"
        successor[s]=t
    phase=offsets(k,[(i,j,1) for i,j in successor.items()],k)
    return ([phase[i] for i in cls],"ok") if phase is not None else (None,"inconsistent-transition")

def target(g,mode,probe_cap):
    n=len(g["a"])
    pay("native",n*2)
    native=[g["a"][g["a"][i]] for i in range(n)]
    if mode=="nosource":
        # Same graph and legal marker witnesses; with arbitrary source r
        # unobserved, at least two distinct outputs remain from source tasks.
        for i in (0,g["a"][0],g["a"][g["a"][0]])[:probe_cap]:
            msg({"op":"probe","i":i})
        return {"native":native,"result":None,"reason":"no-source"}
    with open("/snapshot.json","rb") as f:
        raw=f.read()
    pay("load_snapshot",len(raw))
    taught=json.loads(raw)["table"]
    k=len(taught)
    pay("source_cycle",k)
    cur=0
    index=[]
    for _ in range(k):
        index.append(cur)
        cur=taught[cur]["a"]
    assert cur==0 and len(set(index))==k
    if mode=="quotient":
        phase,reason=quotient(g,k)
    else:
        e=[(i,j,1) for i,j in enumerate(g["a"])]+[(i,j,0) for i,j in enumerate(g["n"])]
        phase=offsets(n,e,k)
        reason="constraint"
    if phase is None:
        return {"native":native,"result":None,"reason":reason}
    evidence=[]
    for i in (0,g["a"][0],g["a"][g["a"][0]])[:probe_cap]:
        evidence.append((i,msg({"op":"probe","i":i})["bit"]))
    candidates=[]
    for j in range(k):
        viable=True
        for i,bit in evidence:
            pay("phase_checks",1)
            if taught[index[(phase[i]+j)%k]]["marker"]!=bit:
                viable=False
                break
        if viable:
            candidates.append(j)
    outs=set()
    for j in candidates:
        pay("pipeline",5*n)
        q=[index[(i+j)%k] for i in phase]
        out=tuple(taught[taught[q[g["a"][g["a"][g["n"][i]]]]]["r"]]["marker"]
                  for i in range(n))
        outs.add(out)
    return {"native":native,"result":list(next(iter(outs))) if len(outs)==1 else None,
            "reason":"identified" if len(outs)==1 else "ambiguous",
            "maps":len(candidates),"distinct_outputs":len(outs)}

def main():
    p=json.loads(sys.stdin.readline())
    if p["mode"]=="teacher":
        out=train(p["graph"],p["marker"],p["r"])
    else:
        out=target(p["graph"],p["mode"],p["probe_cap"])
    msg({"op":"submit","payload":out},False)

try:
    main()
except StopIteration:
    pass
