import hashlib
import json
import sys
from collections import deque


def event(z):
    print(json.dumps(z,separators=(",",":")),flush=True)


def recv(z):
    event(z)
    return json.loads(sys.stdin.readline())["y"]


d=json.loads(sys.stdin.readline())
arm,stage=d["arm"],d["stage"]
data={(x,a):(v,y) for x,a,v,y in d["state"]}
epochs=d["epochs"]
if stage==0:
    for x in range(20):
        data[x,0]=(0,recv({"read":[x,0]}))
else:
    # The two reuse implementations encode and compare the same admissibility relation.
    cache={(x,v):y for (x,a),(v,y) in data.items() if a==0}
    paid=0
    for x in d["routine"]:
        v=epochs[x]
        old=data[x,0]
        if arm=="ordinary":
            h=cache.get((x,v))
        elif arm in ("dependency","save_only"):
            h=old[1] if old[0]==v else None
        else:
            h=None
        if h is not None:
            assert recv({"use":[x,v,h]})==h
        else:
            h=recv({"read":[x,0]})
            paid+=1
        data[x,0]=(v,h)
    assert all(data[x,0][0]==epochs[x] for x in range(20))
    members=[]
    for x in range(20):
        ns={x}
        while True:
            more={data[z,0][1] for z in ns}|{i for i in range(20) if data[i,0][1] in ns}
            if more<=ns:
                break
            ns|=more
        members.append(min(ns))
    seen=set()
    counts={}
    n=2 if arm=="save_only" else min(8,10-paid)
    for _ in range(n):
        x=min(set(range(20))-seen,key=lambda t:(counts.get(members[t],0),
              hashlib.sha256(f"invest:{stage}:{t}".encode()).digest()))
        data[x,stage]=(0,recv({"read":[x,stage]}))
        seen.add(x)
        g=members[x]
        counts[g]=counts.get(g,0)+1
policy={}
for s in range(20):
    q=deque([s])
    found={s:""}
    while q:
        x=q.popleft()
        if len(found[x])==6:
            continue
        for a in range(3):
            if (x,a) in data:
                y=data[x,a][1]
                if y not in found:
                    found[y]=found[x]+str(a)
                    q.append(y)
    policy[str(s)]={str(y):p for y,p in found.items() if y!=s}
event({"snapshot":[[x,a,v,y] for (x,a),(v,y) in sorted(data.items())],"policy":policy})
