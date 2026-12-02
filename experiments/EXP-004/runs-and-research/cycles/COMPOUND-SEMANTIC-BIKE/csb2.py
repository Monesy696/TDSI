"""Two-phase ledger, causal persisted-gap cut and fresh real aggregate tasks."""
import base64
from collections import Counter, defaultdict
from datetime import date
import json
import lzma
from pathlib import Path
import sqlite3
import sys
import tempfile
from hashlib import sha256
from csb1 import load, COLS, canon, digest

HERE=Path(__file__).resolve().parent
OLD_HASH="36cd6a0714045c0b28e0260410c83a96871ee8181d78d632a06dd9b3f093a199"
REGIMES=("valid-late","rotated","stale-rider","withheld-rider")
ARMS=("gap","ordinary-exact","gap-cut","cold")
TASKS={"weekday-share":{"calendar","rider"},"weekly-casual":{"calendar","rider"},"early-month":{"window"}}

def frozen_fit():
    b=lzma.decompress(base64.b64decode((HERE/"csb1"/"primary.json.xz.b64").read_bytes()))
    assert sha256(b).hexdigest()==OLD_HASH
    fitted=json.loads(b)["outcomes"]["0:available:exact"]
    fit=fitted["trace"][-1][0]
    assert digest(fit)==fitted["artifact_sha"] and fitted["old"]
    return fit["model"],fitted["artifact_sha"]

def journey(path,regime,arm,phase_a,phase_b):
    vm=[0]
    def tick():
        vm[0]+=1
        return 0
    db=sqlite3.connect(path)
    db.set_progress_handler(tick,1)
    db.executescript("CREATE TABLE ledger(phase INTEGER PRIMARY KEY, key TEXT, val TEXT, scope TEXT, debit INTEGER);")
    def buy(db,phase,k,offer):
        val,ver=offer[k]
        db.execute("INSERT INTO ledger VALUES(?,?,?,?,?)",(phase,k,json.dumps(val),ver,1))
        return (k,val,ver)
    _=buy(db,0,"calendar",phase_a)
    if arm in ("gap","gap-cut"):
        db.execute("CREATE TABLE gap (waiting TEXT PRIMARY KEY, have TEXT, version TEXT)")
        db.execute("INSERT INTO gap VALUES(?,?,?)",("rider","calendar",phase_a["calendar"][1]))
    db.commit(); db.close()
    db=sqlite3.connect(path)
    db.set_progress_handler(tick,1)
    rec=db.execute("SELECT key,val,scope FROM ledger WHERE phase=0").fetchone()
    epoch=phase_b["calendar"][1]
    memo={rec[0]:json.loads(rec[1])} if rec[2]==epoch and arm!="cold" else {}
    trace=[]
    menu={k:v for k,v in phase_b.items() if v[1]==epoch}
    gap_reads=0
    permit_compound=True
    if arm in ("gap","gap-cut"):
        if arm=="gap-cut":
            db.execute("DELETE FROM gap")
        match=db.execute("SELECT have,version FROM gap WHERE waiting='rider'").fetchone()
        gap_reads=int(match is not None)
        permit_compound=bool(match and match[0] in memo and match[1]==epoch)
    def fitness(k):
        valid=set(memo)|{k}
        potential=sum(reqs<=valid and (name=="early-month" or permit_compound) for name,reqs in TASKS.items())
        return ("calendar" in valid,potential)
    want=max(sorted(menu),key=fitness)
    trace.append(dict(role=want,candidates={k:fitness(k) for k in sorted(menu)},
                      stale=sorted(phase_b.keys()-menu.keys())))
    k,v,s=buy(db,1,want,menu)
    if v is not None and s==epoch:
        memo[k]=v
    db.commit()
    ledger=[list(row) for row in db.execute("SELECT phase,key,val,scope,debit FROM ledger ORDER BY phase")]
    total=sum(row[-1] for row in ledger)
    assert total==2 and [r[0] for r in ledger]==[0,1]
    db.close()
    return dict(bound=memo,ledger=ledger,trace=trace,total=total,gap_row_reads=gap_reads,
                sqlite_vm_steps=vm[0],bytes=path.stat().st_size,scope=epoch)

def expected(hour,day):
    with sqlite3.connect(":memory:") as cx:
        cx.execute("CREATE TABLE d(dt,w,c,r,n)")
        cx.executemany("INSERT INTO d VALUES (?,?,?,?,?)",[(r["dteday"],int(r["workingday"]),int(r["casual"]),int(r["registered"]),int(r["cnt"])) for r in day])
        cx.execute("CREATE TABLE h(dt,hr,n)")
        cx.executemany("INSERT INTO h VALUES (?,?,?)",[(r["dteday"],int(r["hr"]),int(r["cnt"])) for r in hour])
        early=dict(cx.execute("""WITH a AS (
         SELECT d.dt,SUM(h.n) AS n, COUNT(h.hr) AS nobs
         FROM d LEFT JOIN h ON d.dt=h.dt AND h.hr BETWEEN 0 AND 2 GROUP BY d.dt)
         SELECT substr(dt,6,2), CASE WHEN MIN(nobs)=3 THEN SUM(n) ELSE 'unknown' END
         FROM a GROUP BY substr(dt,6,2)"""))
        return {"old-total":dict(cx.execute("SELECT dt,n FROM d")),
                "old-calendar":dict(cx.execute("SELECT dt,w FROM d")),
                "weekday-share":{k:[r,n] for k,r,n in cx.execute("SELECT strftime('%w',dt),SUM(r),SUM(n) FROM d WHERE w=1 GROUP BY strftime('%w',dt)")},
                "weekly-casual":dict(cx.execute("SELECT strftime('%G-W%V',dt),SUM(c) FROM d WHERE w=0 GROUP BY strftime('%G-W%V',dt)")),
                "early-month":early}

def execute(dayrows,aliased,model,roles,scope_matches):
    if not scope_matches:
        return {}
    a,b,_=model
    total=lambda x: x[a]+x[b]
    sums={k:sum(total(x) for x in rows.values()) for k,rows in dayrows.items()}
    res={"old-total":sums}
    if "calendar" in roles:
        work={d:int(v==roles["calendar"]) for d,v in aliased.items()}
        res["old-calendar"]=work
        if "rider" in roles:
            p=roles["rider"]; assert p in (a,b)
            q=a if p==b else b
            share=defaultdict(lambda:[0,0]); week=Counter()
            for d,rows in dayrows.items():
                dt=date.fromisoformat(d)
                if work[d]:
                    k=str((dt.weekday()+1)%7)
                    share[k][0]+=sum(x[p] for x in rows.values())
                    share[k][1]+=sums[d]
                else:
                    iso=dt.isocalendar()
                    week[f"{iso.year:04d}-W{iso.week:02d}"]+=sum(x[q] for x in rows.values())
            res.update({"weekday-share":dict(share),"weekly-casual":dict(week)})
    if "window" in roles:
        band=roles["window"]
        per_month=defaultdict(list)
        for d,rows in dayrows.items():
            per_month[d[5:7]].append(sum(total(rows[h]) for h in band) if all(h in rows for h in band) else "unknown")
        res["early-month"]={m:sum(q) if "unknown" not in q else "unknown" for m,q in per_month.items()}
    return res

def run(source):
    h,d=load(source)
    h=[r for r in h if r["yr"]=="1"]; d=[r for r in d if r["yr"]=="1"]
    assert len(h)==8734 and len(d)==366
    model,old_sha=frozen_fit()
    out={}
    plans={}
    with tempfile.TemporaryDirectory(prefix="csb2-ledger-") as tmp:
        for regime in REGIMES:
            early={"calendar":("amber","v1")}
            v="v2" if regime=="rotated" else "v1"
            late={"calendar":("green" if v=="v2" else "amber",v),
                  "rider":(None if regime=="withheld-rider" else COLS.index("registered"),
                            "retired" if regime=="stale-rider" else v),
                  "window":([0,1,2],v)}
            for arm in ARMS:
                key=regime+":"+arm
                state=journey(Path(tmp)/(key+".db"),regime,arm,early,late)
                filename=Path(tmp)/(key+".json"); filename.write_text(canon(state))
                plans[key]=(filename,late)
        refs=expected(h,d)
        rows=defaultdict(dict)
        for r in h:
            rows[r["dteday"]][int(r["hr"])]=tuple(int(r[k]) for k in COLS)
        for key,(f,pub) in plans.items():
            s=json.loads(f.read_text())
            truth=pub["calendar"][0]
            alt="amber" if truth=="green" else "green"
            cal={r["dteday"]:truth if r["workingday"]=="1" else alt for r in d}
            actual=execute(rows,cal,model,s["bound"],s["scope"]==pub["calendar"][1])
            assert not execute(rows,cal,model,s["bound"],False)
            checks={}
            for name,g in refs.items():
                v=actual.get(name,{})
                stats=Counter("refused" if k not in v else "unknown-correct" if g[k]==v[k]=="unknown"
                              else "exact" if g[k]==v[k] else "wrong" for k in g)
                stats["extra"]+=len(v.keys()-g.keys())
                checks[name]={"counts":{k:n for k,n in stats.items() if n},
                     "pass":not(stats["refused"] or stats["wrong"] or stats["extra"])}
            gained=sum(checks[k]["pass"] for k in TASKS)
            lost=sum(not checks[k]["pass"] for k in ("old-total","old-calendar"))
            out[key]=dict(state=s,actual=actual,checks=checks,gained=gained,lost=lost,net=gained-lost)
    return dict(archived_model=model,archived_artifact_sha=old_sha,references=refs,results=out)
if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
