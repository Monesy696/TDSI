"""Authorized extra-label request over unique extensional rule classes."""
from itertools import combinations
from collections import defaultdict
import json

def as_grid(x):
    return tuple(map(tuple,x))

def trial(ex):
    raw=solve({**ex,"arm":"learned"})
    by_fields=tuple(view(g) for g in ex["inputs"])
    plans=set()
    for m in raw["fits"]:
        ids=[FEATURES.index(k) for k in m["relations"]]
        table={tuple(k):v for k,v in m["mapping"]}
        outputs=[]
        for g,f in zip(ex["inputs"],by_fields):
            vals=[[f[r,c] for c in range(len(g[0]))] for r in range(len(g))]
            outputs.append(tuple(tuple(table[(v[0],)+tuple(v[k+1] for k in ids)] for v in row)
                                 for row in vals))
        plans.add(tuple(outputs))
    pri=len({t[2] for t in plans})
    scores=[]
    arm=ex["arm"]
    before=len(plans)
    selected=None
    steps=0
    if pri>1 and arm!="none":
        for slot in (0,1):
            by=defaultdict(set)
            weights=defaultdict(int)
            for row in plans:
                by[row[slot]].add(row[2])
                weights[row[slot]]+=1
            if arm=="pair-disagreement":
                n=0
                for a,b in combinations(plans,2):
                    steps+=1
                    n+=int(a[2]!=b[2] and a[slot]!=b[slot])
                scores.append((n,len(by)))
            elif arm=="expected-certainty":
                steps+=len(plans)
                scores.append((sum(weights[k] for k,v in by.items() if len(v)==1),len(by)))
            else:
                scores.append((0,len(by)))
        selected=0 if arm=="fixed" else max((0,1),key=lambda i:(scores[i],-i))
        if arm!="fixed" and scores[selected][0]==0:
            selected=None
        if selected is not None:
            print(json.dumps(dict(op="buy",index=selected)),flush=True)
            label=as_grid(json.loads(input())["label"])
            plans={p for p in plans if p[selected]==label}
    after={p[2] for p in plans}
    print(json.dumps(dict(op="commit",before=before,terminal_before=pri,after=len(plans),terminal_after=len(after),
       initial_fits=len(raw["fits"]),base_reason=raw["reason"],selected=selected,ranking=scores,
       work=dict(induction_checks=raw["queries"],planning_checks=steps),prediction=next(iter(after)) if len(after)==1 else None),sort_keys=True),flush=True)
if __name__=="__main__":
    trial(json.loads(input()))
