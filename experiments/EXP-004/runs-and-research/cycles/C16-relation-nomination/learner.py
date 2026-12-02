from collections import Counter
import hashlib
import itertools
import json
import sys


def g(p,x):
    axes,k=p
    return k ^ sum(((x>>j)&1)<<i for i,j in enumerate(axes))


def fit(examples):
    opts=[p for p in itertools.product(itertools.permutations(range(3)),range(8))
          if all(g(p,x)==v for x,v in examples)]
    return (opts[0] if len(opts)==1 else None,len(opts))


def candidates(keys):
    for tri in itertools.combinations(keys,3):
        i,j,z=tri
        yield ("xor",i,j,z)
        for z in tri:
            i,j=(x for x in tri if x!=z)
            yield ("sum",i,j,z)


def discover(a,q):
    allowed=[j for j,p in enumerate(q["maps"]) if p is not None]
    rows=[{j:g(q["maps"][j],r[j]) for j in allowed} for r in a["rows"]]
    n=0; accepted=[]; tested=0
    for op,i,j,k in candidates(allowed):
        tested+=1
        if any(len({r[x] for r in rows})<6 for x in (i,j,k)):
            continue
        def residual(r):
            return r[i]^r[j]^r[k] if op=="xor" else (r[k]-r[i]-r[j])%8
        if a["arm"]=="ordinary":
            groups=Counter(residual(r) for r in rows)
            n+=len(rows)
            if len(groups)==1:
                accepted.append([op,i,j,k,next(iter(groups))])
        else:
            it=iter(rows)
            off=residual(next(it)); n+=1
            for r in it:
                rr=residual(r); n+=1
                if rr!=off:
                    break
            else:
                accepted.append([op,i,j,k,off])
    fitted=accepted[0] if len(accepted)==1 else None
    return dict(bundle=dict(maps=q["maps"],scope=q["scope"],version=2,rule=fitted),
                candidates=accepted,templates=tested,residual_ops=n,decoder_calls=len(rows)*len(allowed))


def apply(a,q):
    out=[]; calls=0
    for scope,version,xy in a["calls"]:
        if scope!=q["scope"] or version!=q["version"]:
            out.append("denied"); continue
        if q["rule"] is None:
            out.append(None); continue
        op,i,j,k,c=q["rule"]
        x,y=(g(q["maps"][idx],v) for idx,v in zip((i,j),xy,strict=True))
        calls+=2
        z=x^y^c if op=="xor" else (x+y+c)%8
        domain=[raw for raw in range(8) if g(q["maps"][k],raw)==z]
        calls+=8
        assert len(domain)==1
        out.append(domain[0])
    return dict(answers=out,mapper_calls=calls)


def main():
    a=json.loads(sys.stdin.readline())
    if a["phase"]=="prior":
        o={"fits":[fit(ex) for ex in a["examples"]]}
    else:
        with open("/snapshot.json","rb") as f:
            raw=f.read()
        assert hashlib.sha256(raw).hexdigest()==a["sha"]
        q=json.loads(raw)
        o=discover(a,q) if a["phase"]=="nominate" else apply(a,q)
        o["read_bytes"]=len(raw)
    print(json.dumps(o,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
