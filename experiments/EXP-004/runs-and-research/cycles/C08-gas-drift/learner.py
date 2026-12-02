"""Frozen prediction and deliberate review policies, stdout only."""
import hashlib
import json
import math
import statistics as st
import sys
from bisect import bisect_right
from collections import defaultdict

d = json.loads(sys.stdin.readline())
assert set(d) == {"base", "history", "live"}
src = d["base"]
assert len(src)==445 and [a[0] for a in d["history"]]==list(range(2,8))
assert [a[0] for a in d["live"]]==[8,9,10]


def tr(v):
    return [math.copysign(math.log1p(abs(x)), x) for x in v]


source = [(tr(x),y) for x,y in src]
scale = [max(st.pstdev(v),1e-6) for v in zip(*(x for x,y in source))]
centers = [[st.mean(v) for v in zip(*(x for x,y in source if y==k))]
           for k in range(1,7)]


def describe(x):
    v=tr(x)
    order=sorted((sum(((a-b)/s)**2 for a,b,s in zip(v,c,scale)), k)
                 for k,c in enumerate(centers,1))
    dist, k=order[0]
    return k, math.log1p(order[1][0])-math.log1p(dist), dist


hist = [(b,describe(x),y) for b, rows in d["history"] for x,y in rows]
cuts=[]
for i in (1,2):
    s=sorted(p[i] for _,p,_ in hist)
    cuts.append([s[len(s)//3],s[2*len(s)//3]])


def group(p):
    return (p[0],bisect_right(cuts[0],p[1]),bisect_right(cuts[1],p[2]))


pool = defaultdict(lambda:[0,0])
each = defaultdict(lambda:[0,0])
q_global = sum(p[0]!=y for _,p,y in hist)/len(hist)
for b,p,y in hist:
    g=group(p)
    for z in (pool[g],each[b,g]):
        z[0]+=p[0]!=y
        z[1]+=1


def risk(pair, prior):
    return (pair[0]+8*prior)/(pair[1]+8)


def h(b,i):
    return hashlib.sha256(f"c08-v1:{b}:{i}".encode()).hexdigest()


out={}
for b, rows in d["live"]:
    base=[describe(x) for x in rows]
    keys=[h(b,i) for i in range(len(rows))]
    metrics={k:[] for k in ("uniform","confidence","distance","pooled","recent","trust")}
    for p in base:
        g=group(p)
        pooled=risk(pool[g],q_global)
        rr=[risk(each[w,g],pooled) for w in range(2,8)]
        for k,s in zip(metrics,(0,-p[1],p[2],pooled,rr[-1],max(rr))):
            metrics[k].append(s)
    out[b]={"pred":"".join(str(p[0]) for p in base),
            "check":{k:sorted(range(len(rows)),key=lambda i:(-v[i],keys[i]))[:32]
                     for k,v in metrics.items()}}
print(json.dumps(dict(blocks=out,history=len(hist),global_error=q_global,cuts=cuts),allow_nan=False))
