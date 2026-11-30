"""Opaque arithmetic fit and an equal-information policy intervention."""
from functools import lru_cache
from itertools import combinations
import json

def fit(ex):
    cols=range(len(ex["rows"][0]))
    tests=[(x,y,z) for x,y in combinations(cols,2) for z in cols if z not in (x,y)]
    identities=[(x,y,z) for x,y,z in tests if all(v[x]+v[y]==v[z] for v in ex["rows"])]
    model=identities[0] if len(identities)==1 else None
    live={}; requested=set(); scores=0
    dep=tuple(frozenset(v) for v in ex["dependencies"].values())
    def value(have):
        nonlocal scores
        scores+=1
        return sum(clause<=have for clause in dep)
    @lru_cache(maxsize=None)
    def exact(have,menu,b):
        if not menu or not b:
            return value(have)
        return max(exact(have|{a},menu-{a},b-1) for a in menu)
    if model:
        for left in (2,1):
            menu=frozenset(ex["menu"])-requested
            known=frozenset(live)
            utilities={a:exact(known|{a}, menu-{a}, left-1 if ex["arm"]=="exact" else 0) for a in menu}
            act=min(menu,key=lambda a:(-utilities[a],a))
            if utilities[act]<=value(known):
                break
            requested.add(act)
            print(json.dumps(dict(op="buy",key=act,scope=ex["scope"],utility=utilities)),flush=True)
            receipt=json.loads(input())
            if receipt:
                assert receipt["key"]==act and receipt["scope"]==ex["scope"]
                live[act]=receipt["value"]
    print(json.dumps(dict(op="commit",model=model,term_tests=len(tests),scope=ex["scope"],
                          uses=live,utility_evaluations=scores),sort_keys=True),flush=True)
if __name__=="__main__":
    fit(json.loads(input()))
