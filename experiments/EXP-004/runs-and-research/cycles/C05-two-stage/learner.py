"""Fit only from data in the packet or a mounted, accepted source artifact."""
import itertools
import json
import sys

N=8
LINEAR=[0]+[1<<i for i in range(N)]
QUAD=LINEAR+[a|b for a,b in itertools.combinations(LINEAR[1:],2)]

def send(v,reply=False):
    print(json.dumps(v,separators=(",",":")),flush=True)
    if reply:
        return json.loads(sys.stdin.readline())

def debit(kind,n):
    if n and not send({"op":"charge","kind":kind,"n":n},True)["ok"]:
        raise StopIteration

def fit(examples,masks):
    if not send({"op":"permit_fit","upper":2*len(examples)*len(masks)+len(masks)+3},True)["ok"]:
        raise StopIteration
    debit("fit",len(examples)*len(masks))
    rows={}
    reduct=0
    inconsistent=False
    for x,y in examples:
        row=sum((int(x&m==m)<<j) for j,m in enumerate(masks))
        while row:
            piv=row.bit_length()-1
            if piv not in rows:
                rows[piv]=(row,y)
                break
            previous,rhs=rows[piv]
            row^=previous
            y^=rhs
            reduct+=1
        if not row and y:
            inconsistent=True
    debit("eliminate",reduct)
    if inconsistent:
        return None,"incompatible",len(rows)
    if len(rows)!=len(masks):
        return None,"rank",len(rows)
    result=0
    debit("substitute",len(rows))
    for p,(row,rhs) in sorted(rows.items()):
        if ((row&result).bit_count()%2)!=rhs:
            result|=1<<p
    return sorted(m for j,m in enumerate(masks) if (result>>j)&1),"fit",len(rows)

def source(raw):
    return [fit([(x,ys[j]) for x,ys in raw],LINEAR)[0] for j in range(2)]

def compact(old,raw):
    a,b=old
    debit("transform",len(raw)*(len(a)+len(b)+1))
    feature=lambda x,p:sum(x&m==m for m in p)%2
    obs=[(feature(x,a)+2*feature(x,b),y) for x,y in raw]
    terms,state,rank=fit(obs,[0,1,2,3])
    if terms is None:
        return None,state,rank
    polys={0:[0],1:a,2:b,3:[m|n for m in a for n in b]}
    budget=sum(len(polys[t]) for t in terms)+len(a)*len(b)
    debit("compile",budget)
    out=set()
    for t in terms:
        for term in polys[t]:
            out.symmetric_difference_update((term,))
    return sorted(out),state,rank

def main():
    p=json.loads(sys.stdin.readline())
    mode=p["mode"]
    if mode=="source":
        out={"stage1":source(p["source_raw"])}
    else:
        if mode in ("retain","hybrid"):
            with open("/snapshot.json","rb") as f:
                raw=f.read()
            debit("load_snapshot",len(raw))
            old=json.loads(raw)
        elif mode=="rebuild":
            old=source(p["source_raw"])
        else:
            old=None
        fn=(lambda:compact(old,p["stage2_raw"])) if old is not None else (lambda:fit(p["stage2_raw"],QUAD))
        terms,state,rank=fn()
        initial=state
        if mode=="hybrid" and terms is None:
            terms,state,rank=fit(p["stage2_raw"],QUAD)
        if terms is not None:
            debit("write_model",len(terms)+1)
        out={"terms":terms,"status":state,"first_status":initial,"rank":rank,
             "source_state":old}
    send({"op":"submit","out":out})

try:
    main()
except StopIteration:
    pass
