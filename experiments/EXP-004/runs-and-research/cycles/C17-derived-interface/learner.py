import hashlib
import itertools
import json
import sys


def code(p,x):
    js,k=p
    return k^sum(((x>>j)&1)<<i for i,j in enumerate(js))


def op(f,x,y,c):
    return x^y^c if f=="xor" else (x+y+c)%8


def rebuild(src):
    maps=src["maps"]
    r=[[code(p,v) for p,v in zip(maps,row,strict=True)] for row in src["rows"]]
    fits=[]; ops=0
    for group in itertools.combinations(range(4),3):
        for kind in ("xor","sum"):
            for k in (group[-1:] if kind=="xor" else group):
                i,j=(a for a in group if a!=k)
                residual=[(a[k]^a[i]^a[j] if kind=="xor" else (a[k]-a[i]-a[j])%8) for a in r]
                ops+=len(residual)
                if len(set(residual))==1:
                    fits.append([kind,i,j,k,residual[0]])
    assert len(fits)==1
    return fits[0],dict(source_rows=len(r),old_map_calls=4*len(r),old_residual_ops=ops)


class Lower:
    def __init__(self,p,kind):
        self.p,self.kind=p,kind
        self.call_count,self.primitive_ops=0,0

    def evaluate(self,a,b):
        if self.p["rule"] is None:
            return None
        f,i,j,_,c=self.p["rule"]
        x,y=code(self.p["maps"][i],a),code(self.p["maps"][j],b)
        self.primitive_ops+=3
        if self.kind=="inline":
            return x^y^c if f=="xor" else (x+y+c)&7
        self.call_count+=1
        return op(f,x,y,c)


def nominate(a,q):
    q["version"]=2
    counters=dict(source_rows=0,old_map_calls=0,old_residual_ops=0)
    if q["kind"]=="rebuild":
        old=q.pop("history")
        r,counters=rebuild(old)
        q["rule"]=r
    g=Lower(q,q["kind"])
    dist=[]
    i,j=q["roles"]
    for a0,b0,x,y in a["rows"]:
        u=g.evaluate(a0,b0)
        dist.append(({"a":code(q["maps"][i],a0),"b":code(q["maps"][j],b0),"x":x,"u":u},y))
    names=("a","b","x") if q["rule"] is None else ("a","b","x","u")
    aliases=[]
    for name in names:
        m={}
        for r,y in dist:
            m.setdefault(r[name],set()).add(y)
        if all(len(s)==1 for s in m.values()):
            aliases.append(name)
    proposals=[]; steps=0
    if not aliases:
        for name,kind in itertools.product((n for n in names if n!="x"),("xor","sum")):
            delta=[y^r[name]^r["x"] if kind=="xor" else (y-r[name]-r["x"])%8 for r,y in dist]
            steps+=len(delta)
            if len(set(delta))==1:
                proposals.append([name,kind,delta[0]])
    q["proposal"]=proposals[0] if len(proposals)==1 else None
    return dict(bundle=q,aliases=aliases,proposals=proposals,feature_decoder_calls=2*len(dist),
       lower_calls=g.call_count,lower_primitives=g.primitive_ops,upper_fit_ops=steps,**counters)


def apply(a,q):
    g=Lower(q,q["kind"]); answers=[]
    i,j=q["roles"]; call_decode=0
    for scope,version,a0,b0,x in a["calls"]:
        if scope!=q["scope"] or version!=q["version"]:
            answers.append("denied"); continue
        if q["proposal"] is None:
            answers.append(None); continue
        col,f,c=q["proposal"]
        if col=="u":
            z=g.evaluate(a0,b0)
        elif col=="a":
            z=code(q["maps"][i],a0); call_decode+=1
        else:
            z=code(q["maps"][j],b0); call_decode+=1
        answers.append(op(f,z,x,c))
    return dict(answers=answers,lower_calls=g.call_count,lower_primitives=g.primitive_ops,
                feature_decoder_calls=call_decode)


def main():
    a=json.loads(sys.stdin.readline())
    with open("/snapshot.json","rb") as f:
        raw=f.read()
    assert hashlib.sha256(raw).hexdigest()==a["sha"]
    q=json.loads(raw)
    out=(nominate if a["phase"]=="fit" else apply)(a,q)
    out["read_bytes"]=len(raw)
    print(json.dumps(out,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
