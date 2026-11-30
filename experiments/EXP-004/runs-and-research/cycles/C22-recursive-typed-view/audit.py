"""Reconstruct a three-hop relation declaratively, independent of either evaluator."""
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path
import sys
import gzip
import base64


def seal(o):
    b=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(b).hexdigest(),size=len(b))


def extract(d):
    return [[{(int(x),y) for x,ys in branch.items() for y in ys} for branch in rel] for rel in d]


def analyse(a,b):
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    sha="d2bf22555a87534e935899d19721be690bfe50fa1e9a720435043cd816a12262"
    p=Path(__file__).resolve().parent.parent/"C21-typed-relations/results/primary.json.gz.b64"
    old=gzip.decompress(base64.b64decode(p.read_bytes()))
    assert hashlib.sha256(old).hexdigest()==a["prior_sha"]==sha and a["ipc"]["processes"]==96
    old=json.loads(old)["worlds"]
    canon={}; rs=list(range(4))
    grammar=list(itertools.product(rs,(0,1),rs,(0,1)))
    worlds=a["worlds"]
    assert set(worlds)=={"forward","reverse","alias","mix"}
    for name,w in worlds.items():
        key="chain" if name in ("forward","alias") else "converge"
        assert w["archive"]==key
        prior=old[key]["arms"]["indexed"]["tape"][1]["fit"]["state"]
        assert w["old_rule"]==prior["view"] and w["old_fact_rows"]==old[key]["legal_edges"]
        rel=extract(prior["base"])
        assert rel==[[{(v,u) if d else (u,v) for s,u,v in old[key]["legal_edges"] if s==r}
                       for d in (0,1)] for r in rs]
        k=tuple(prior["view"])
        def mid(rule):
            r,d,s,e=rule
            return [(x,h,y) for x,h in rel[r][d] for h2,y in rel[s][e]
                    if h==h2 and x%5==0 and h%5 in (1,2) and y%5 in (3,4)]
        pk={x:(h,y) for x,h,y in mid(k)}
        assert len(pk)==16 and w["old_ports"]==[[x,y,h] for x,(h,y) in sorted(pk.items())]
        other=[i*5+({3,4}-{pk[i*5][1]%5}).pop() for i in range(16)]
        links=set(map(tuple,w["links"]))
        assert len(links)==64
        bands=[set(),set()]
        excepted=[]
        truth={}
        for i in range(16):
            x=5*i
            h,y=pk[x]
            u,v,q=(other[(i+m)%16] for m in (1,2,3))
            bi=i<2 or (name=="alias" and i<4)
            incoming=u if bi else v
            assert {(y,u),(incoming,y),(other[i],q),(q,other[i])}<=links
            right=name=="reverse" or (name=="mix" and i%2)
            truth[x,incoming if right else u]=[h,y]
            if i<4:
                bands[i//2].update(((x,u),(x,v)))
            else:
                excepted.extend(((x,u),(x,v)))
                if i<12: excepted.append((x,pk[5*((i+5)%16)][1]))
        assert list(map(tuple,w["goals"]))==excepted and len(set(excepted))==32
        assert [list(q)+[v] for q,v in sorted(truth.items())]==w["terminal_truth"]
        assert not set(excepted).intersection(*bands) and not (set(excepted)&(bands[0]|bands[1]))
        ends=[links,{(y,x) for x,y in links}]
        left={r:mid(r) for r in grammar}
        triples={(r,d):{(x,z):sorted([list((h,y)) for a,h,y in left[r]
                                      for ys,t in ends[d] if a==x and ys==y and z==t])
                         for x,z in (bands[0]|bands[1]|set(excepted))}
                 for r in grammar for d in (0,1)}
        canon[name]={}
        for arm,z in w["arms"].items():
            built=z["build"]; base=built["state"]["base"]; directive=k if arm in ("reuse","fused") else None
            assert base==prior["base"] and extract(built["state"]["link"])==[ends]
            assert built["link_index_rows"]==64 and built["read_bytes"]==0 and z["credits"]==[64,68,72]
            ext=built["state"]["link"]; lab=[]; winner=None; seen=[]; snapcount=Counter()
            saved=[]
            def qcounts(t,d,pairs):
                ct=Counter(tests=0,queries=0,lookups=0,visits=0,prior_calls=0)
                if not pairs:
                    return ct
                r,o,s,e=t
                for x,z in pairs:
                    ct["queries"]+=1
                    hs={h for a,h in rel[r][o] if a==x}; hn={h for h in hs if h%5 in (1,2)}
                    if arm=="reuse":
                        ct["prior_calls"]+=1; ct["lookups"]+=1+len(hn)
                        ct["visits"]+=len(hs)
                        for h in hn:
                            yl={y for b,y in rel[s][e] if b==h}
                            ct["visits"]+=len(yl)
                            for y in yl:
                                if y%5 in (3,4):
                                    ct["lookups"]+=1
                                    ct["visits"]+=sum(a==y for a,b in ends[d])
                    else:
                        ys={y for y,b in ends[d] if b==z}
                        ct["lookups"]+=2; ct["visits"]+=len(hs)+len(ys)
                        for y in ys:
                            if y%5 in (3,4):
                                ct["lookups"]+=1; ct["visits"]+=sum(a==y for h,a in rel[s][e])
                return ct
            for i,f in enumerate(z["epochs"]):
                op=dict(arm=arm,base=base,link=ext,epoch=i,upper=winner)
                assert seal(op)==f["operation"] and seal(dict(op,labels=lab,rule=built["state"]["rule"]))==f["history"]
                assert built["state"]["rule"]==(list(directive) if directive else None)
                got=f["application"]
                if winner is None:
                    scores=[None]*32
                    cnt=qcounts(None,None,[])
                else:
                    rs2,d=winner
                    scores=[[bool(ws),ws[0] if ws else None] for q in excepted for ws in [triples[tuple(rs2),d][q]]]
                    cnt=qcounts(rs2,d,excepted)
                assert got["counts"]==dict(cnt) and got["read_bytes"]==f["operation"]["size"]
                assert got["output"]==scores+[None]
                marks=["refuse" if v is None else "exact" if v==[q in truth,truth.get(q)] else "wrong"
                       for q,v in zip(excepted,scores,strict=True)]
                assert f["marks"]==marks
                snapcount.update(cnt)
                snapcount["snapshot_write"]+=f["history"]["size"]+f["operation"]["size"]
                snapcount["snapshot_read"]+=got["read_bytes"]
                saved.append(dict(Counter(marks),typed_refusal=1))
                if i==2: break
                tx=z["tape"][i]; v=tx["fit"]
                ex=tx["labels"]
                assert sorted(tuple(c[:2]) for c in ex)==sorted(bands[i])
                assert all(ans==((x,y) in truth) for x,y,ans in ex)
                lab+=ex
                cnt=qcounts(None,None,[]); pool=[]
                scope=([directive] if directive else grammar if arm=="joint" else [])
                for t,d in itertools.product(scope,(0,1)):
                    cnt["tests"]+=1
                    for x,y,ans in lab:
                        cnt.update(qcounts(t,d,[(x,y)]))
                        if bool(triples[t,d][x,y])!=ans:
                            break
                    else:
                        pool.append([list(t),d])
                seen.append(pool); winner=pool[0] if len(pool)==1 else None
                assert v["surviving"]==pool and v["counts"]==dict(cnt)
                assert v["state"]==dict(op,epoch=i+1,labels=lab,upper=winner,rule=built["state"]["rule"])
                snapcount.update(cnt)
                snapcount["snapshot_read"]+=v["read_bytes"]
                assert v["read_bytes"]==f["history"]["size"]
            canon[name][arm]=dict(epochs=saved,surviving=seen,metrics=dict(snapcount),new_credits=z["credits"][-1])
        assert canon[name]["reuse"]["epochs"]==canon[name]["fused"]["epochs"]
        for arm,t in canon[name].items():
            assert all(not ep.get("wrong",0) for ep in t["epochs"])
            assert [ep.get("exact",0) for ep in t["epochs"]]==[0,0,32 if
                    name in ("forward","reverse") and arm!="denied" else 0]
    return dict(results=canon,physical=[a["physical"],b["physical"]],ipc=a["ipc"],prior_sha=sha,
                replay_equal=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
