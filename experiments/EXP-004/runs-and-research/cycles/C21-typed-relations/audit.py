"""Relational fact-join oracle and direct reconstruction of every observed fit."""
import hashlib
import itertools
import json
import sys
from collections import Counter


def seal(o):
    b=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(b).hexdigest(),size=len(b))


def analyse(a,b):
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    assert a["ipc"]["processes"]==96
    cases=a["worlds"]; terms=list(map(tuple,a["terminal"]))
    assert len(terms)==len(set(terms))==32
    assert terms==[(5*i,5*i+3+j) for i in range(4,16) for j in range(2)]+[(5*i,5*(i-1)+3) for i in range(5,13)]
    assert set(cases)=={"chain","converge","alias","context"}
    sig=[0,1,2,3]
    candidates=list(itertools.product(sig,[0,1],sig,[0,1]))
    out={}
    for name,w in cases.items():
        edges=w["legal_edges"]
        assert len(edges)==len(set(map(tuple,edges)))==64
        rel={(r,d):{(v,u) if d else (u,v) for s,u,v in edges if r==s}
             for r in sig for d in (0,1)}
        expected={}
        for t in candidates:
            r,d,s,e=t
            expected[t]={ (x,y): sorted({h for x1,h in rel[r,d] if x1==x and h%5 in (1,2)
                                          and (h,y) in rel[s,e]})
                          for x in range(0,80,5) for y in range(80) if y%5 in (3,4)}
        # Independently find the semantic source/sink relation with a fact join.
        q0=expected[0,0,1,0]; q1=expected[2,0,3,1]
        q={k:h[0] for k in q0 for h in [q1[k] if name=="converge" or
                (name=="context" and k[0]//5%2==1) else q0[k]] if h}
        assert [[x,y,h] for (x,y),h in sorted(q.items())]==w["truth"] and len(q)==16
        out[name]={}
        for arm,z in w["arms"].items():
            base=z["build"]["state"]["base"]
            if arm in ("indexed","ordinary"):
                assert [[{(int(x),y) for x,vals in d.items() for y in vals} for d in bin]
                         for bin in base]==[[rel[r,d] for d in (0,1)] for r in sig]
            elif arm=="inline":
                assert base==edges
            else:
                assert arm=="no-base" and base is None
            cap=8 if base is None else 72
            assert z["build"]["build_edges"]==cap-8 and z["build"]["read_bytes"]==0
            assert z["debits"]==[dict(kind=k,phase=i,charged=c,total=cap-8+4*i)
                                 for i,(k,c) in enumerate((("base",cap-8),("label",4),("label",4)))]
            labels=[]; view=None; epochs=[]; survivors=[]; stats=Counter()
            def tally(t,pairs):
                cnt=Counter(templates=0,visits=0,lookups=0,pairs=0)
                for x,y in pairs:
                    cnt["pairs"]+=1
                    r,d,s,e=t
                    left=sum(a==x for a,h in rel[r,d])
                    via=sum(a==x and h%5 in (1,2) for a,h in rel[r,d])
                    if arm=="ordinary":
                        cnt["lookups"]+=2
                        cnt["visits"]+=left+sum(b==y for h,b in rel[s,e])
                    elif arm=="indexed":
                        cnt["lookups"]+=1+via
                    elif arm=="inline":
                        cnt["visits"]+=len(edges)*(1+via)
                return cnt
            for ep,t in enumerate(z["epochs"]):
                runtime=dict(base=base,arm=arm,epoch=ep,view=view)
                assert t["operation"]==seal(runtime) and t["history"]==seal(dict(runtime,labels=labels))
                stats["snapshot_writes"]+=t["operation"]["size"]+t["history"]["size"]
                assert t["terminal"]["read_bytes"]==t["operation"]["size"]
                stats["snapshot_reads"]+=t["terminal"]["read_bytes"]
                answers=( [None for _ in terms] if view is None else
                         [[bool(v),v[0] if v else None] for qpair in terms
                           for v in [expected[tuple(view)][qpair]]])
                assert t["terminal"]["result"]==answers+[None]
                want=[ "refuse" if v is None else "exact" if v==[p in q,q.get(p)] else "wrong"
                        for p,v in zip(terms,answers,strict=True)]
                assert t["verdicts"]==want
                epochs.append(dict(Counter(want),type_denials=1))
                ct=tally(view,terms) if view is not None else tally(None,[])
                assert t["terminal"]["counts"]==dict(ct)
                stats.update(ct)
                if ep==2:
                    break
                tx=z["tape"][ep]
                want_label=[[5*i,5*i+3+j,(5*i,5*i+3+j) in q]
                            for i in range(ep*2,ep*2+2) for j in range(2)]
                assert tx["legal_labels"]==want_label
                assert not set((x,y) for x,y,_ in want_label).intersection(terms)
                labels+=want_label
                fit=tx["fit"]
                cnt=tally(None,[])
                pool=[]
                if base is not None:
                    for c in candidates:
                        for x,y,ans in labels:
                            cnt.update(tally(c,[(x,y)]))
                            if bool(expected[c][x,y])!=ans:
                                break
                        else:
                            pool.append(list(c))
                        cnt["templates"]+=1
                survivors.append(pool)
                view=pool[0] if len(pool)==1 else None
                assert fit["counts"]==dict(cnt) and fit["surviving"]==pool
                assert fit["state"]==dict(base=base,arm=arm,epoch=ep+1,view=view,labels=labels)
                assert fit["read_bytes"]==t["history"]["size"]
                stats.update(cnt)
                stats["snapshot_reads"]+=fit["read_bytes"]
            out[name][arm]=dict(epochs=epochs,metrics=dict(stats),admitted=view,profiles=survivors,observation_units=cap)
        lookup=out[name]
        for arm in ("indexed","ordinary","inline"):
            assert lookup[arm]["epochs"]==lookup["indexed"]["epochs"]
            assert lookup[arm]["profiles"]==lookup["indexed"]["profiles"]
        for arm,res in lookup.items():
            assert [e.get("exact",0) for e in res["epochs"]]==[0,0,32 if arm!="no-base"
                      and name in ("chain","converge") else 0]
            assert all(not e.get("wrong",0) for e in res["epochs"])
    return dict(metrics=out,physical=[a["physical"],b["physical"]],ipc=a["ipc"],
                actual_execution_replayed=True,independent_person_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(path)) for path in sys.argv[1:])),sort_keys=True,indent=2))
