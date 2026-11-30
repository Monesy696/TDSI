"""Fixed, bounded object/grid enumerator; no repository or external answer access."""
from collections import Counter
from itertools import product
import json

def cut(g,pixels):
    if not pixels:
        return None
    y1=min(y for y,x in pixels); y2=max(y for y,x in pixels)
    x1=min(x for y,x in pixels); x2=max(x for y,x in pixels)
    return tuple(tuple(g[y][x] if (y,x) in pixels else 0 for x in range(x1,x2+1)) for y in range(y1,y2+1))

def components(g):
    pending={(y,x) for y,row in enumerate(g) for x,v in enumerate(row) if v!=0}
    pieces=[]
    while pending:
        seed=min(pending)
        color=g[seed[0]][seed[1]]
        todo=[seed]; one=set(); pending.remove(seed)
        while todo:
            y,x=todo.pop()
            one.add((y,x))
            for p in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if p in pending and g[p[0]][p[1]]==color:
                    pending.remove(p); todo.append(p)
        pieces.append(one)
    return pieces

OPS=("id","rot","transpose","flip-x","flip-y","bbox","largest","smallest","rare","common","double-x","double-y")
def op(g,k):
    if g is None:
        return None
    if k=="id": return g
    if k=="rot": return tuple(tuple(r) for r in zip(*g[::-1]))
    if k=="transpose": return tuple(tuple(r) for r in zip(*g))
    if k=="flip-x": return tuple(r[::-1] for r in g)
    if k=="flip-y": return g[::-1]
    if k in ("double-x","double-y"):
        n=len(g) if k=="double-y" else len(g[0])
        if 2*n>30: return None
        return g+g if k=="double-y" else tuple(r+r for r in g)
    cells={(y,x) for y,r in enumerate(g) for x,v in enumerate(r) if v}
    if k=="bbox":
        return cut(g,cells)
    if k in ("largest","smallest"):
        groups=components(g)
        if not groups: return None
        size=(max if k=="largest" else min)(map(len,groups))
        fits=[s for s in groups if len(s)==size]
        return cut(g,fits[0]) if len(fits)==1 else None
    count=Counter(g[y][x] for y,x in cells)
    if not count: return None
    score=(min if k=="rare" else max)(count.values())
    keys=[c for c in count if count[c]==score]
    if len(keys)!=1: return None
    return cut(g,{(y,x) for y,x in cells if g[y][x]==keys[0]})

def grid(a):
    return tuple(tuple(r) for r in a)

def solve(case):
    learn=[(grid(q["input"]),grid(q["output"])) for q in case["demos"]]
    future=[grid(r) for r in case["inputs"]]
    evaluations=0
    # Two-step grammar; identity covers every shorter program.
    fits=[]
    flags=set()
    for p,q in product(OPS,repeat=2):
        def invoke(g):
            nonlocal evaluations
            evaluations+=1
            return op(op(g,p),q)
        if all(invoke(x)==y for x,y in learn):
            fits.append([p,q])
            flags.add(tuple(invoke(x) for x in future))
    unique=next(iter(flags)) if len(flags)==1 else None
    why="ok" if unique and all(x is not None for x in unique) else "unsupported" if not flags else "incompatible"
    return dict(op="commit",programs=fits,collisions=len(flags),predictions=unique if why=="ok" else None,
                terminal_prediction_type=why, evaluated_pipelines=evaluations, universe=len(OPS)**2)

if __name__=="__main__":
    print(json.dumps(solve(json.loads(input())),sort_keys=True),flush=True)
