import hashlib
import json
import sys

N=24


def enc(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def output(o):
    print(enc(o).decode(),flush=True)


def obtain(d):
    b=open("/snapshot.json","rb").read()
    assert hashlib.sha256(b).hexdigest()==d["sha"]
    return json.loads(b),len(b)


def build(edges,kind,scope):
    adj=[[] for _ in range(N)]
    for x,y in edges:
        adj[x].append(y)
    cells=[]
    scans=0
    for x in range(N):
        seen={x}
        q=[x]
        while q:
            for y in adj[q.pop()]:
                scans+=1
                if y not in seen:
                    seen.add(y)
                    q.append(y)
        cells.append(sum(1<<i for i in seen) if kind=="bits" else sorted(seen))
    return {"rows":cells,"kind":kind,"scope":scope},scans


class Node:
    def __init__(self,o):
        self.o=o
        self.count=0
        self.denied=0

    def call(self,x,scope):
        if self.o["scope"]!=scope or type(x) is not int or not 0<=x<N:
            self.denied+=1
            raise ValueError("scope")
        self.count+=1
        q=self.o["rows"][x]
        return {i for i in range(N) if q>>i&1} if self.o["kind"]=="bits" else set(q)


def main(d):
    p=d["phase"]
    if p=="build":
        o,s=build(d["edges"],d["kind"],d["scope"])
        output({"node":o,"scans":s})
        return
    value,nb=obtain(d)
    if p=="apply":
        assert set(value)=={"table","scope"} and d["scope"]==value["scope"]
        output({"selected":[value["table"][x].get(str(y)) for x,y in d["targets"]],
                "bytes":nb,"apply_calls":len(d["targets"])})
        return
    arm=d["arm"]
    s=d["scope"]
    scans=0
    if arm=="rebuild":
        assert set(value)=={"edges"}
        value,scans=build(value["edges"],"list",s)
    if arm=="removed":
        assert value=={"disabled":True}
        reach=[{i} for i in range(N)]
        n_ok=n_deny=0
    else:
        n=Node(value)
        for x,tag in [(0,s+"-wrong"),(-1,s)]:
            try:
                n.call(x,tag)
            except ValueError:
                pass
            else:
                raise AssertionError("incorrect scope accepted")
        reach=[n.call(x,s) for x in range(N)]
        n_ok,n_deny=n.count,n.denied
    ancestors=[{x for x,row in enumerate(reach) if i in row} for i in range(N)]
    covered=set()
    observations=[]
    left=set(range(N))
    for _ in range(5):
        i=min(left,key=lambda x:(-len(ancestors[x]-covered),
              hashlib.sha256(f"node-probe:{x}".encode()).digest()))
        output({"probe":i})
        y=json.loads(sys.stdin.readline())["y"]
        observations.append((i,y))
        left.remove(i)
        covered|=ancestors[i]
    upper=[{} for _ in range(N)]
    for a,b in observations:
        for x in sorted(ancestors[a]):
            for y in sorted(reach[b]):
                upper[x].setdefault(str(y),[a,b])
    output({"upper":{"table":upper,"scope":s},"node_calls":n_ok,"denied":n_deny,
            "source_rescans":scans,"bytes":nb})


main(json.loads(sys.stdin.readline()))
