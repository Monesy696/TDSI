import sys,json,re,hashlib,sqlite3
from collections import Counter
from pathlib import Path
from contract import SOURCE,fold,sha,SUPPORT,wire,EPOCH
def supported(frame,domain):
    selected=[frame[k] for k in domain if k in frame]
    return sum(len(v)>1 for v in selected)>=SUPPORT and sum(len(v)==1 for v in selected)>=SUPPORT
def eval_(r):
    content=Path(SOURCE).read_bytes()
    assert hashlib.sha256(content).hexdigest()==r["source"]["source"]
    pattern=re.compile(r"^[0-9]+:([^\s:]+):\*\.([A-Za-z0-9_+-]+)$",re.M)
    facts=sorted(set(pattern.findall(content.decode())))
    train=[x for x in facts if fold(x[1])<2]
    test=[x for x in facts if fold(x[1])>=2]
    assert len(train)==r["dev_count"]
    pred=r["learn"]["proposal"];imp=r["learn"]["impl"]
    assert sha(pred)==r["sealed"] and pred["depends"]==sha(imp)
    assert pred["epoch"]==EPOCH and pred["selector"]=="committed-domain"
    # Instantiate semantic role from the independently committed proposal: no task-name answer table.
    lhs=f"c{pred['key']}"; rhs=f"c{pred['member']}"
    assert lhs!=rhs and {lhs,rhs}=={"c0","c1"} and lhs!="c0"
    with sqlite3.connect(":memory:") as db:
        db.execute("create table rel(c0 text,c1 text)")
        db.executemany("insert into rel values(?,?)",test)
        universe={}
        for a,b in db.execute(f"select distinct {lhs},{rhs} from rel order by {lhs},{rhs}"):
            universe.setdefault(a,[]).append(b)
        good=r["result"];assert good["lineage"]==sha(imp)
        assert good["actual_old_calls"]==db.execute("select count(distinct c0) from rel").fetchone()[0]
        assert good["actual_old_return_rows"]==len(test)
    covered=[k for k,v in sorted(universe.items()) if len(v)>1]
    plain=[k for k,v in sorted(universe.items()) if len(v)==1]
    assert supported(universe,list(universe))
    assert good["outputs"]==universe
    bad=r["forced_wrong"]["outputs"]
    wrong=sum(bad.get(k)!=v for k,v in universe.items());assert wrong==len(covered)
    assert not supported(universe,r["negative"]["vacuous_scope"])
    assert all(r["negative"][k] is None for k in ("wrong_epoch","wrong_dependency","revoked"))
    for rows,cap in ((r["ledger"],r["normal_cap"]),(r["short_ledger"],r["short_cap"])):
        debt=0
        for x in rows:
            assert x["before"]==debt and x["ok"]==(debt+x["asked"]<=cap)
            debt+=x["asked"] if x["ok"] else 0
            assert debt==x["after"]
    assert not r["short_ledger"][-1]["ok"]
    ids=[x["op"] for x in r["ledger"]];assert ids.index("seal")<max(i for i,a in enumerate(ids) if a=="receipt")
    return dict(proposals=1,grounded=1,exact_held=len(universe),ambiguous_held=len(covered),single_held=len(plain),
                wrong_forced=wrong,min_support_gate=SUPPORT,vacuous_refused=True,
                actual_earlier_interface_calls=r["result"]["actual_old_calls"],old_versions_denied=3,
                cap_negative=True,competitor_tested=False)
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(wire(eval_(json.load(f))).decode())
