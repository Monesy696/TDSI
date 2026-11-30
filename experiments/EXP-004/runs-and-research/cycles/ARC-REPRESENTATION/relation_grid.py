"""Derive a piecewise color map from composable nonlocal position relations."""
from collections import defaultdict
from itertools import combinations
import json

FEATURES=("hole","bbox","row-between","col-between","any-between","both-between","adjacent")
def view(g):
    h=len(g); w=len(g[0])
    points={(r,c) for r in range(h) for c in range(w)}
    filled={(r,c) for r,c in points if g[r][c]!=0}
    boundary={(r,c) for r,c in points if r in (0,h-1) or c in (0,w-1)}
    unseen=points-filled
    queue=list(unseen & boundary)
    visited=set(queue)
    def neighbors(rc):
        r,c=rc
        return ((r+1,c),(r-1,c),(r,c+1),(r,c-1))
    while queue:
        pt=queue.pop()
        for n in neighbors(pt):
            if n in unseen and n not in visited:
                queue.append(n)
                visited.add(n)
    row=defaultdict(list); col=defaultdict(list)
    for r,c in filled:
        row[r].append(c); col[c].append(r)
    rr=[r for r,_ in filled]; cc=[c for _,c in filled]
    coords={}
    for r,c in sorted(points):
        hor=bool(row[r] and min(row[r])<c<max(row[r]))
        ver=bool(col[c] and min(col[c])<r<max(col[c]))
        box=bool(rr and cc and min(rr)<r<max(rr) and min(cc)<c<max(cc))
        coords[r,c]=(g[r][c],(r,c) in unseen-visited,box,hor,ver,hor or ver,hor and ver,
                     any(n in filled for n in neighbors((r,c))))
    return coords

def solve(inp):
    demo=inp["demos"]
    tests=inp["inputs"]
    csp=inp["arm"]=="direct"
    if any(len(d["input"])!=len(d["output"]) or len(d["input"][0])!=len(d["output"][0]) for d in demo):
        return dict(op="commit",prediction=None,reason="shape",fits=[],rows=0,queries=0)
    geometries=[view(x["input"]) for x in demo]
    previews=[view(x) for x in tests]
    masks=[()] if inp["arm"]=="local" else [()]+[(k,) for k in range(len(FEATURES))]+list(combinations(range(len(FEATURES)),2))
    fits=[]
    preds=set()
    events=0
    work=0
    for fields in masks:
        def key(vals):
            return (vals[0],)+tuple(vals[d+1] for d in fields)
        data=[(key(vals),d["output"][r][c]) for geo,d in zip(geometries,demo) for (r,c),vals in geo.items()]
        events+=len(data)
        lookup={}
        if csp:
            # Independent sorted group consistency plus complete extensional table.
            group=defaultdict(set)
            for k,v in data:
                group[k].add(v)
                work+=1
            if any(len(s)!=1 for s in group.values()):
                continue
            lookup={k:next(iter(s)) for k,s in group.items()}
        else:
            # Streaming learned role cache, discard at the first counterexample.
            bad=False
            for k,v in data:
                work+=1
                if lookup.setdefault(k,v)!=v:
                    bad=True
                    break
            if bad:
                continue
        if any(key(vals) not in lookup for geo in previews for vals in geo.values()):
            continue
        pred=tuple(tuple(tuple(lookup[key(geo[r,c])] for c in range(len(g[0]))) for r in range(len(g)))
                   for g,geo in zip(tests,previews))
        preds.add(pred)
        fits.append(dict(relations=[FEATURES[i] for i in fields],mapping=sorted(lookup.items())))
    pred=next(iter(preds)) if len(preds)==1 else None
    return dict(op="commit",prediction=pred,reason="emit" if pred is not None else "ambiguity" if preds else "no-model",
                fits=fits,rows=events,queries=work)
if __name__=="__main__":
    print(json.dumps(solve(json.loads(input())),sort_keys=True),flush=True)
