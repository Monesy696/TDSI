import hashlib
import json
import sys
from collections import deque


def send(z):
    print(json.dumps(z,separators=(",",":")),flush=True)


d=json.loads(sys.stdin.readline())
n=20
arm=d["arm"]
stage=d["stage"]
edges=[tuple(a) for a in d["state"]]
assert len(edges)==(0,20,24)[stage]
if stage==0:
    group=list(range(n))
elif arm=="quotient":
    parent=list(range(n))
    def root(i):
        while parent[i]!=i:
            i=parent[i]
        return i
    for x,a,y in edges:
        if a==0:
            p,q=sorted((root(x),root(y)))
            parent[q]=p
    group=[root(i) for i in range(n)]
elif arm=="ordinary_scc":
    forward={x:y for x,a,y in edges if a==0}
    def accessible(i):
        seen=set()
        while i not in seen:
            seen.add(i)
            i=forward[i]
        return seen
    rr=[accessible(i) for i in range(n)]
    group=[min(j for j in rr[i] if i in rr[j]) for i in range(n)]
else:
    group=list(range(n))
used=set()
counts={}
for i in range((20,4,4)[stage]):
    def key(x):
        h=hashlib.sha256(f"probe-v1:{stage}:{x}".encode()).digest()
        return (0 if arm=="hash" or stage==0 else counts.get(group[x],0),h)
    x=min(set(range(n))-used,key=key)
    send({"probe":[x,stage]})
    z=json.loads(sys.stdin.readline())
    assert set(z)=={"observation"}
    edges.append((x,stage,z["observation"]))
    used.add(x)
    counts[group[x]]=counts.get(group[x],0)+1
graph=[[] for _ in range(n)]
for x,a,y in sorted(edges,key=lambda e:(e[0],e[1])):
    graph[x].append((a,y))
policy={}
for s in range(n):
    found={s:""}
    q=deque([s])
    while q:
        x=q.popleft()
        if len(found[x])==6:
            continue
        for a,y in graph[x]:
            if y not in found:
                found[y]=found[x]+str(a)
                q.append(y)
    policy[str(s)]={str(y):p for y,p in found.items() if y!=s}
send({"snapshot":edges,"policy":policy,"groups":group})
