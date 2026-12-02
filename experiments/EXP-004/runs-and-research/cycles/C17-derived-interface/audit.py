"""Independent composition, provenance and score reconstruction."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def calc(f,x,y,c):
    if f=="sum":
        return (x+y+c)&7
    return sum(2**k*((x//(2**k)+y//(2**k)+c//(2**k))%2) for k in range(3))


def seal(o):
    raw=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return {"sha":hashlib.sha256(raw).hexdigest(),"size":len(raw)}


def audit(a,b):
    assert all(a[x]==b[x] for x in ("worlds","source_sha","ipc"))
    assert a["ipc"]["processes"]==32
    data={}
    counts={arm:Counter() for arm in ("reuse","inline","rebuild","without")}
    for name,w in a["worlds"].items():
        ty,_,_,_,low_c=w["source_rule"]
        train,test=w["train"],w["exam"]
        assert len(train)==48 and len(test)==32
        assert not ({(r[2],r[3]) for r in train}&{(r[2],r[3]) for r in test})
        for x,y,c,l,target in train+test:
            assert l==calc(ty,x,y,low_c)
            oracle={
                 "xor-plus":lambda:calc("sum",l,c,1),
                 "plus-xor":lambda:calc("xor",l,c,6),
                 "alias":lambda:l,
            }.get(name)
            if oracle:
                assert target==oracle()
        if name in ("xor-plus","plus-xor","alias"):
            m={"xor-plus":lambda u,x:calc("sum",u,x,1),
               "plus-xor":lambda u,x:calc("xor",u,x,6),
               "alias":lambda u,x:u}[name]
            essential=[]
            triples=list(itertools.product(range(8),repeat=3))
            for i in range(3):
                groups={}
                for v in triples:
                    groups.setdefault(v[:i]+v[i+1:],set()).add(m(calc(ty,*v[:2],low_c),v[2]))
                essential.append(any(len(g)>1 for g in groups.values()))
            assert all(essential)==(name!="alias") and essential==w["all_roles_essential"]
        local={}
        for arm,j in w["arms"].items():
            f=j["fit"]
            out=j["execution"]
            proposal=f["bundle"]["proposal"]
            assert seal(f["bundle"])==j["export"]
            assert "history" not in f["bundle"]
            assert f["read_bytes"]==j["source"]["size"] and out["read_bytes"]==j["export"]["size"]
            assert f["bundle"]["rule"]==(None if arm=="without" else w["source_rule"])
            options={"a":0,"b":1,"x":2}
            if arm!="without":
                options["u"]=3
            aliases=[]
            for field,i in options.items():
                # A functional projection cannot disagree on any pair with the same feature.
                if not any(p[i]==q[i] and p[-1]!=q[-1] for p,q in itertools.combinations(train,2)):
                    aliases.append(field)
            assert aliases==f["aliases"]
            want=[]
            if not aliases:
                for field,i in options.items():
                    if field=="x":continue
                    for fn,k in itertools.product(("xor","sum"),range(8)):
                        if all(calc(fn,r[i],r[2],k)==r[4] for r in train):
                            want.append([field,fn,k])
            assert f["proposals"]==want and proposal==(want[0] if len(want)==1 else None)
            assert out["answers"][-2:]==["denied"]*2
            for r,got,mark in zip(test,out["answers"][:-2],j["verdict"],strict=True):
                if proposal is None:
                    assert got is None and mark=="refuse"
                else:
                    col,fn,k=proposal
                    assert got==calc(fn,r[options[col]],r[2],k)
                    assert mark==("exact" if got==r[-1] and all(w["all_roles_essential"]) else "wrong")
            row=Counter(j["verdict"])
            for stage,z in (("fit",f),("apply",out)):
                for key in ("lower_calls","lower_primitives","feature_decoder_calls"):
                    row[stage+"_"+key]=z[key]
            for key in ("source_rows","old_map_calls","old_residual_ops","upper_fit_ops"):
                row[key]=f[key]
            row["source_bytes"]=f["read_bytes"];row["result_bytes"]=out["read_bytes"]
            row["denials"]=2
            counts[arm].update(row)
            local[arm]=dict(row,aliases=aliases,proposal=proposal)
        assert len({tuple(w["arms"][arm]["execution"]["answers"]) for arm in ("reuse","inline","rebuild")})==1
        data[name]=local
    return dict(counts=counts,worlds=data,replay_equal=True,formal_confirmation=False)


if __name__=="__main__":
    print(json.dumps(audit(*(json.load(open(p)) for p in sys.argv[1:])),sort_keys=True,indent=2))
