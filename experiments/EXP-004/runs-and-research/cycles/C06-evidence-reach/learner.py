import itertools
import math
import json
import sys

def call(x,wait=True):
    print(json.dumps(x,separators=(",",":")),flush=True)
    if wait:
        return json.loads(sys.stdin.readline())

def pay(k,n):
    if n and not call({"op":"work","k":k,"n":n})["ok"]:
        raise StopIteration

def teach(raw):
    pay("fit_table",len(raw)*2)
    table={}
    for x,z in raw:
        tok=x//8
        if tok in table and table[tok]!=z:
            return None
        table[tok]=z
    return [table[k] for k in range(16)] if len(table)==16 else None

def inc(base,x):
    y=x
    for b in base:
        y=min(y,y^b)
    return (base+[y]) if y else base

def charge(m,a,f):
    groups={m[i][0] for i in a}
    return sum(f[k] for k in groups)+sum(m[i][2] for i in a)

def select(mode,p,table):
    m=p["menu"];f=p["fees"];cap=p["budget"]
    decoded=[(table[x//8] if table is not None else x//8) for _,x,_ in m]
    pay("representation",len(m))
    if mode=="exact":
        best=None
        n=len(m)
        counts=range(1,min(4,n)+1)
        pay("planning",sum(math.comb(n,j)*(2+j*5) for j in counts))
        batches=itertools.chain.from_iterable(itertools.combinations(range(n),j) for j in counts)
        for q in batches:
            price=charge(m,q,f)
            if price>cap:
                continue
            basis=[]
            for i in q:
                basis=inc(basis,decoded[i])
            rank=len(basis)
            key=(-rank,price,len(q),q)
            if best is None or key<best:
                best=key
        return list(best[-1]) if best else []
    picked=[]
    basis=[]
    while len(picked)<4:
        left=[i for i in range(len(m)) if i not in picked]
        pay("planning",5*len(left))
        valid=[i for i in left if inc(basis,decoded[i])!=basis and charge(m,picked+[i],f)<=cap]
        if not valid:
            break
        # Cheapest new independent row by incremental price, with stable tie break.
        i=min(valid,key=lambda j:(charge(m,picked+[j],f),j))
        basis=inc(basis,decoded[i])
        picked.append(i)
    return picked

def read_snapshot():
    with open("/snapshot.json","rb") as f:
        raw=f.read()
    pay("load_table",len(raw))
    return json.loads(raw)

def solve(table,stream):
    pay("fit_target",16*len(stream))
    compatible=[h for h in range(16) if all((h&table[x//8]).bit_count()%2==y for x,y in stream)]
    if len(compatible)!=1:
        return {"prediction":None,"hypotheses":len(compatible)}
    h=compatible[0]
    pay("compile",16)
    prediction=[(h&v).bit_count()%2 for v in table]
    return {"prediction":prediction,"hypotheses":1}

def main():
    p=json.loads(sys.stdin.readline())
    mode=p["mode"]
    if mode=="source":
        out=teach(p["raw"])
    elif mode in ("fit_retain","fit_rebuild"):
        table=read_snapshot() if mode=="fit_retain" else teach(p["raw"])
        out=solve(table,p["stream"])
    else:
        table=None if mode=="raw" else read_snapshot()
        ids=select(mode,p,table)
        for i in ids:
            call({"op":"sample","i":i})
        out=ids
    call({"op":"submit","out":out},False)

try:
    main()
except StopIteration:
    pass
