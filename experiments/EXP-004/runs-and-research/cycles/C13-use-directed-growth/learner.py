import hashlib
import itertools
import json
import sys
from collections import Counter,deque


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def emit(x):
    print(enc(x).decode(),flush=True)


def build(a):
    n=a["n"]
    adj=[[] for i in range(n)]
    for x,y in a["arcs"]:
        adj[x].append(y)
    rows=[]; visits=0
    for i in range(n):
        q=deque([i]); path={i:[i]}
        while q:
            u=q.popleft()
            for v in sorted(adj[u]):
                visits+=1
                if v not in path:
                    path[v]=path[u]+[v]
                    q.append(v)
        rows.append([path.get(j) for j in range(n)])
    return dict(node=dict(n=n,scope=a["scope"],v=0,paths=rows,paid=[]),
                edge_visits=visits)


class Index:
    def __init__(self,node):
        self.node=node
        self.calls=0
    def path(self,x,y):
        self.calls+=1
        return self.node["paths"][x][y]
    def route(self,s,t,paid):
        for b,a in paid:
            if a is None:
                continue
            pre,post=self.path(s,b),self.path(a,t)
            if pre is not None and post is not None and len(pre)+len(post)-1<=5:
                return [pre,[b,a],post]
        return None


def revise(q,a,idx):
    assert a["scope"]==q["scope"] and a["v"]==q["v"]+1
    work=Counter(tuple(p) for p in a["requests"])
    use=[idx.path(*p) is not None for p in a["requests"]]
    pending=set(a["bridges"])-{b for b,_ in q["paid"]}
    anchors=a["anchors"]
    order=lambda b,slot: hashlib.sha256(enc([a["salt"],a["v"],slot,b])).hexdigest()
    reserve=min(pending,key=lambda b:order(b,"reserve"))
    def pay(b):
        emit({"probe":b})
        obs=json.loads(sys.stdin.readline())
        assert obs["b"]==b and (obs["out"] is None or obs["out"] in anchors)
        q["paid"].append([b,obs["out"]])
        pending.remove(b)
    pay(reserve)
    todo=[(s,t) for s,t in sorted(work) if idx.route(s,t,q["paid"]) is None]
    def ok(s,t,b,v):
        left,right=idx.path(s,b),idx.path(v,t)
        return left is not None and right is not None and len(left)+len(right)-1<=5
    score={b:0 for b in sorted(pending)}
    tested=0
    if a["arm"]=="ordinary":
        incidence={}
        for p in todo:
            s,t=p
            for b,v in itertools.product(sorted(pending),anchors):
                incidence[p,b,v]=ok(s,t,b,v)
                tested+=1
        for (p,b,v),valid in incidence.items():
            score[b]+=work[p]*valid
        cells=len(incidence)
    else:
        for b in score:
            for v in anchors:
                for s,t in todo:
                    fits=ok(s,t,b,v)
                    tested+=1
                    score[b]+=(1 if a["arm"]=="flat" else work[s,t])*fits
        cells=0
    target=min(score,key=lambda b:(-score[b],order(b,"target")))
    pay(target)
    q["v"]=a["v"]
    return dict(node=q,reserve=reserve,target=target,scores=score,work_base_hits=use,
                outstanding=[list(p) for p in todo],potential_tests=tested,table_cells=cells)


def main():
    a=json.loads(sys.stdin.readline())
    if a["phase"]=="build":
        emit(build(a))
        return
    with open("/snapshot.json","rb") as f:
        b=f.read()
    assert hashlib.sha256(b).hexdigest()==a["sha"]
    q=json.loads(b)
    idx=Index(q)
    if a["phase"]=="revise":
        out=revise(q,a,idx)
    else:
        assert a["phase"]=="apply"
        ans=[]
        for scope,version,s,t in a["calls"]:
            if scope!=q["scope"] or version!=q["v"] or not (0<=s<q["n"] and 0<=t<q["n"]):
                ans.append("denied")
            else:
                ans.append(idx.route(s,t,q["paid"]))
        out={"answers":ans}
    out.update(read_bytes=len(b),lower_calls=idx.calls)
    emit(out)


if __name__=="__main__":
    main()
