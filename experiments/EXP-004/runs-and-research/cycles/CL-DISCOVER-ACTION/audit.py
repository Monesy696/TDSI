import functools
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sqlite3
import sys

SOURCE=Path(__file__).resolve().parent.parent/"CL-CYCLIC-TRANSFER/data/partial.json"

def orm(x):
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE e(a,b)")
    root=x["nodes"][0]
    root=next(a for a in x["nodes"] if "." not in a)
    base=set(map(tuple,x["stated"]))
    option=list(map(tuple,x["optional"]))
    actual=set(map(tuple,x["real"]))
    def g(w): return base|{e for i,e in enumerate(option) if w&(1<<i)}
    w0=next(w for w in range(16) if g(w)==actual)
    @functools.cache
    def state(w,cut):
        db.execute("DELETE FROM e")
        db.executemany("INSERT INTO e VALUES(?,?)",g(w)-({cut} if cut else set()))
        t=set(db.execute("""WITH RECURSIVE f(a,b) AS (SELECT a,b FROM e UNION
            SELECT f.a,e.b FROM f JOIN e ON f.b=e.a) SELECT * FROM f"""))
        top={b for a,b in t if a==root}|{root}
        two=sum((a,b) in t and (b,a) in t for a,b in combinations(x["nodes"],2))
        return top,two
    return base,root,w0,state

def check(path):
    raw=SOURCE.read_bytes()
    x=json.loads(raw)
    a=json.loads(Path(path).read_text())
    assert a["fixture"]==hashlib.sha256(raw).hexdigest()
    data={}
    for f,rec in a["data"].items():
        base,root,ref,state=orm(x[f])
        assert ref==rec["reference"] and rec["negatives"]["debit"]==0
        report={}
        for mode,rr in rec["policies"].items():
            benefits=[]; costs=[]; queries=[]; cuts=[]
            for w,row in enumerate(rr["branches"]):
                assert row["world"]==w
                receipt=row["paid"]
                query={q["i"]:q["value"] for q in receipt}
                assert len(query)==len(receipt)<=2
                for i,q in enumerate(receipt,1):
                    assert q["spent"]==i and bool(w&(1<<q["i"])) is q["value"]
                poss=[i for i in range(16) if all(bool(i&(1<<k)) is y for k,y in query.items())]
                assert poss==row["posterior"]
                proof=row["action"]; cut=proof["cut"]
                cuts.append(cut)
                used=len(receipt)+(cut is not None)
                assert proof["spent"]==used<=3
                if cut is None:
                    assert proof["status"]=="refused"
                    val=0
                else:
                    assert proof["status"]=="applied"
                    edge=tuple(cut); assert edge in base and edge[0]!=root
                    effects=[]
                    for v in poss:
                        r0,n0=state(v,None); r1,n1=state(v,edge)
                        assert r0==r1 and n0>n1
                        effects.append(n0-n1)
                        if v==w:
                            assert proof["actual"]==dict(before=n0,after=n1,preserved=True,
                                                       difference=n0-n1,protected=len(r0))
                            val=n0-n1
                    assert proof["minimum"]==min(effects)
                benefits.append(val); costs.append(used); queries.append(len(receipt))
            assert len(benefits)==16
            if mode=="reserve": assert not any(queries)
            if mode=="fixed": assert sum(queries)==32
            report[mode]=dict(benefits=benefits,total_benefit=sum(benefits),actions=sum(v>0 for v in benefits),
                           costs=sum(costs),queries=sum(queries),realized_actual=benefits[ref],
                           actual_action=cuts[ref],actual_queries=queries[ref],cuts=cuts,
                           compiled=rr["compiled"])
        for mode,y in report.items():
            rb=report["reserve"]["benefits"]; rc=report["reserve"]["cuts"]
            y["changed_targets"]=sum(a!=b for a,b in zip(y["cuts"],rc))
            y["unlocked"]=sum(a==0 and b>0 for a,b in zip(rb,y["benefits"]))
            y["lost"]=sum(a>0 and b==0 for a,b in zip(rb,y["benefits"]))
        data[f]=dict(reference=ref,policies=report,evaluator_graphs=rec["evaluator_graphs"])
    return data

if __name__=="__main__":
    a,b=map(check,sys.argv[1:])
    assert a==b
    print(json.dumps(a,sort_keys=True,indent=2))
