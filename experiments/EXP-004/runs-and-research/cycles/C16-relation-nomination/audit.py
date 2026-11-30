"""Independent nomination and pure two-argument execution checks."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def seal(x):
    raw=enc(x)
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def f_eval(kind,x,y,off):
    if kind=="sum":
        return (x+y+off)&7
    z=0
    for k in range(3):
        unit=2**k
        z+=unit*((x//unit+y//unit+off//unit)%2)
    return z


def oracle_candidates(rows,columns):
    out=[]
    if not rows:
        return out
    for triple in itertools.combinations(columns,3):
        if any(len(set(r[k] for r in rows))<6 for k in triple):
            continue
        for kind in ("xor","sum"):
            for k in (triple[-1:] if kind=="xor" else triple):
                i,j=tuple(c for c in triple if c!=k)
                for c in range(8):
                    if all(f_eval(kind,r[i],r[j],c)==r[k] for r in rows):
                        out.append([kind,i,j,k,c])
    return out


def analyse(a,b):
    assert a["worlds"]==b["worlds"] and a["ipc"]==b["ipc"] and a["ipc"]["processes"]==35
    totals={arm:Counter() for arm in ("stream","ordinary","removed")}
    detail={}
    for world,w in a["worlds"].items():
        train,test=w["train"],w["test"]
        split=w["split_pair"]
        assert not {tuple(r[k] for k in split) for r in train}&{tuple(r[k] for k in split) for r in test}
        assert [[m[v] for m,v in zip(w["maps"],r,strict=True)] for r in w["public_rows"]]==train
        for ms,examples in zip(w["maps"],w["calibrated"],strict=True):
            assert sorted(ms)==list(range(8))
            assert [[i,ms[i]] for i in [0,1,2,4]]==examples
        per={}
        for arm,k in w["arms"].items():
            d=k["nomination"]
            columns=[i for i,p in enumerate(k["prior"]["maps"]) if p is not None]
            assert columns==([0,1,3] if arm=="removed" else [0,1,2,3])
            test_candidates=oracle_candidates(train,columns)
            assert sorted(test_candidates)==sorted(d["candidates"])
            rule=d["bundle"]["rule"]
            assert rule==(test_candidates[0] if len(test_candidates)==1 else None)
            assert seal(k["prior"])==k["prior_meta"] and seal(d["bundle"])==k["execute_meta"]
            assert d["read_bytes"]==k["prior_meta"]["size"]
            ans=k["execution"]
            assert ans["read_bytes"]==k["execute_meta"]["size"] and ans["answers"][-2:]==["denied"]*2
            assert len(ans["answers"])==len(test)+2 and len(test)==(16 if world=="ambiguous" else 32)
            s=Counter(decode_calls=d["decoder_calls"],fit_residual_ops=d["residual_ops"],
                      templates=d["templates"],candidates=len(test_candidates),prior_bytes=d["read_bytes"],
                      bundle_bytes=ans["read_bytes"],apply_map_calls=ans["mapper_calls"],denials=2)
            assert s["decode_calls"]==len(train)*len(columns)
            assert s["apply_map_calls"]==(10*len(test) if rule else 0)
            seen=set(); distinct=set()
            for r,(scope,version,args),got,status in zip(test,k["calls"][:-2],ans["answers"][:-2],k["marks"],strict=True):
                assert scope==w["scope"] and version==2
                if rule is None:
                    assert got is None and status=="refuse"
                else:
                    op,i,j,z,c=rule
                    key=(r[i],r[j]); distinct.add(key)
                    if any((q[i],q[j])==key for q in train):
                        seen.add(key)
                    assert [w["maps"][i][args[0]],w["maps"][j][args[1]]]==list(key)
                    assert w["maps"][z][got]==f_eval(op,*key,c)
                    assert status==("exact" if w["maps"][z][got]==r[z] else "wrong")
                s[status]+=1
            s["unseen_distinct_pairs"]=len(distinct-seen)
            s["seen_distinct_pairs"]=len(seen)
            per[arm]=dict(s,rule=rule)
            totals[arm].update(s)
        assert per["stream"]["rule"]==per["ordinary"]["rule"]
        assert w["arms"]["stream"]["execution"]==w["arms"]["ordinary"]["execution"]
        detail[world]=per
    return dict(totals=totals,worlds=detail,logical_replay_equal=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(path)) for path in sys.argv[1:])),indent=2,sort_keys=True))
