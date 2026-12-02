"""Induce colors as literal IDs or context-dependent roles from demonstrations."""
from collections import Counter, defaultdict
import json

# This module is appended to the immutable P01 geometry library, with main removed.
FRAMES=("id","bbox","largest","smallest","rare","common")
TRANSFORMS=((),("rot",),("rot","rot"),("rot","rot","rot"),
            ("flip-x",),("flip-y",),("transpose",),("transpose","rot","rot"))

def palette(g):
    c=Counter(v for row in g for v in row if v!=0)
    role={v:1+sum(m>n for m in c.values()) for v,n in c.items()}
    groups=Counter(role.values())
    dec={n:v for v,n in role.items() if groups[n]==1}
    return {**role,0:0},{**dec,0:0}

def shape(g):
    return (len(g),len(g[0])) if g else (0,0)

def synthesize(case):
    demo=[(grid(i["input"]),grid(i["output"])) for i in case["demos"]]
    inputs=[grid(x) for x in case["inputs"]]
    arm=case["arm"]
    srcs=[x for x,y in demo]+inputs
    targets=[y for x,y in demo]
    semantics=[palette(x) for x in srcs]
    trials=Counter()
    fits=[]
    signatures=set()
    conflict=False
    first=None
    frames={"literal"} if arm=="absolute" else {"literal","relative"}
    for f in FRAMES:
        for turns in TRANSFORMS:
            transformed=[]
            for g in srcs:
                x=op(g,f)
                for action in turns:
                    x=op(x,action)
                transformed.append(x)
            trials["geometry"]+=1
            if any(shape(x)!=shape(y) for x,y in zip(transformed,targets)) or any(x is None for x in transformed):
                continue
            for domain in sorted(frames):
                for out in sorted(frames):
                    trials["representation"]+=1
                    facts=defaultdict(set)
                    for n,y in enumerate(targets):
                        x=transformed[n]; src,dec=semantics[n]
                        rev={v:k for k,v in dec.items()}
                        for xr,yr in zip(x,y):
                            for a,b in zip(xr,yr):
                                key=src[a] if domain=="relative" else a
                                facts[key].add((b,rev.get(b,-1)))
                                trials["cells"]+=1
                    lookup={}
                    if arm=="direct-csp":
                        possible=[("c",k) for k in range(10)]
                        if out=="relative":
                            possible += [("r",k) for k in range(10)]
                        for key,evidence in sorted(facts.items()):
                            lookup[key]={p for p in possible if all(v[0 if p[0]=="c" else 1]==p[1] for v in evidence)}
                            trials["role_checks"]+=len(possible)*len(evidence)
                    else:
                        for key,evidence in sorted(facts.items()):
                            pieces=[{("c",p)}|({("r",r)} if out=="relative" and r>=0 else set()) for p,r in evidence]
                            lookup[key]=set.intersection(*pieces)
                            trials["role_checks"]+=len(pieces)
                    if not all(lookup.values()):
                        continue
                    remainder=transformed[len(demo):]
                    valid={k:set(v) for k,v in lookup.items()}
                    for offset,g in enumerate(remainder,len(demo)):
                        enc,dec=semantics[offset]
                        for c in {a for r in g for a in r}:
                            m=enc[c] if domain=="relative" else c
                            valid[m]={t for t in valid.get(m,()) if t[0]=="c" or t[1] in dec}
                    if any(not v for v in valid.values()):
                        trials["out_of_domain"]+=1
                        continue
                    rows=[]
                    varies=False
                    for offset,g in enumerate(remainder,len(demo)):
                        enc,dec=semantics[offset]
                        def color(c):
                            nonlocal varies
                            key=enc[c] if domain=="relative" else c
                            values={t[1] if t[0]=="c" else dec[t[1]] for t in valid[key]}
                            varies |= len(values)>1
                            return min(values)
                        rows.append(tuple(tuple(color(c) for c in r) for r in g))
                    pred=tuple(rows)
                    # All alternatives are assignments shared across demonstrations and tests.
                    # A varying cell implies at least two valid joint outputs; do not select one.
                    fits.append(dict(frame=f,turns=turns,domain=domain,codomain=out,
                                     terms=[[k,sorted(v)] for k,v in sorted(valid.items())],
                                     varying=varies))
                    signatures.add(pred)
                    conflict |= varies
                    if first is None: first=pred
    status="exactly-one-prediction" if fits and not conflict and len(signatures)==1 else "ambiguous" if fits else "no-model"
    return dict(op="commit",fits=fits,work=dict(trials),status=status,examples=len(demo),
                prediction=first if status=="exactly-one-prediction" else None)

if __name__=="__main__":
    print(json.dumps(synthesize(json.loads(input())),sort_keys=True),flush=True)
