"""Cross-grain fit and matched scoped acquisition; separate SQLite terminal reference."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import TextIOWrapper
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import types
from zipfile import ZipFile
from source_audit import SOURCE

HERE=Path(__file__).resolve().parent
W00=HERE.parents[1]/"W00"/"gate"
COLS=("casual","registered","cnt","hr","weekday","mnth","weathersit")
DEP={"work-share":["calendar","rider"],"nonwork-peak":["calendar","rider"],"early-window":["window"]}

def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(x):
    return sha256(canon(x).encode()).hexdigest()
def load(path):
    assert sha256(Path(path).read_bytes()).hexdigest()==SOURCE
    with ZipFile(path) as z:
        def read(f):
            return tuple(csv.DictReader(TextIOWrapper(z.open(f),encoding="ascii",newline="")))
        doc=z.read("Readme.txt").decode("ascii",errors="replace").lower()
        assert all(w in doc for w in ("workingday","registered","casual","hr"))
        return read("hour.csv"), read("day.csv")

def gold(hour,day):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE d(k,m,w,c,r,n)")
        db.execute("CREATE TABLE h(k,hr,n)")
        db.executemany("INSERT INTO d VALUES (?,?,?,?,?,?)",[(r["dteday"],*[int(r[k]) for k in ("mnth","workingday","casual","registered","cnt")]) for r in day])
        db.executemany("INSERT INTO h VALUES (?,?,?)",[(r["dteday"],int(r["hr"]),int(r["cnt"])) for r in hour])
        old=dict(db.execute("SELECT k,n FROM d"))
        share={str(m):[r,n] for m,r,n in db.execute("SELECT m,SUM(r),SUM(n) FROM d WHERE w=1 GROUP BY m")}
        peak={str(m):list(db.execute("SELECT k,c FROM d WHERE w=0 AND m=? ORDER BY c DESC,k LIMIT 1",(m,)).fetchone()) for m in range(1,13)}
        early={k:n if c==3 else "unknown" for k,n,c in db.execute(
            "SELECT d.k,SUM(h.n),COUNT(h.hr) FROM d LEFT JOIN h ON d.k=h.k AND h.hr IN (0,1,2) GROUP BY d.k")}
        return {"old-total":old,"work-share":share,"nonwork-peak":peak,"early-window":early}

def evaluate(fit,scope,rows,cal,windows):
    ans={"old-total":dict.fromkeys(rows,"refuse"),"early-window":dict.fromkeys(rows,"refuse"),
         "work-share":{str(m):"refuse" for m in range(1,13)}, "nonwork-peak":{str(m):"refuse" for m in range(1,13)}}
    if fit["scope"]!=scope or not fit["model"]:
        return ans,0
    p,q,_=fit["model"]
    def total(vals):
        return sum(x[p]+x[q] for x in vals)
    uses=fit["uses"]
    ans["old-total"]=tot={d:total(v.values()) for d,v in rows.items()}
    if "window" in uses:
        band=windows[uses["window"]]
        ans["early-window"]={d:total(r[h] for h in band) if all(h in r for h in band) else "unknown" for d,r in rows.items()}
    if {"calendar","rider"}<=uses.keys():
        r=uses["rider"]; assert r in (p,q)
        c=q if p==r else p
        for m in range(1,13):
            ds=[d for d in rows if int(d[5:7])==m]
            work=[d for d in ds if cal[d]==uses["calendar"]]
            cand=[(sum(rec[c] for rec in rows[d].values()),d) for d in ds if d not in work]
            val,date=min(cand,key=lambda x:(-x[0],x[1]))
            ans["nonwork-peak"][str(m)]=[date,val]
            ans["work-share"][str(m)]=[sum(v[r] for d in work for v in rows[d].values()),sum(tot[d] for d in work)]
    return ans,sum(map(len,rows.values()))

def run(path):
    hour,day=load(path)
    train=sorted((r for r in hour if r["yr"]=="0" and int(digest([r["dteday"],"dev"])[:8],16)%2==0),
                 key=lambda r:digest(["CSB1",r["instant"]]))[:256]
    sys.path.insert(0,str(W00))
    iso=types.ModuleType("csb_iso"); iso.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),iso.__file__,"exec"),iso.__dict__)
    todo={}
    with tempfile.TemporaryDirectory(prefix="csb1-") as tmp:
        iso.HERE=Path(tmp)
        shutil.copyfile(HERE/"learner.py",iso.HERE/"learner.py")
        for flip in (0,1):
            keys=COLS if flip==0 else ("hr","cnt","registered","weathersit","casual","mnth","weekday")
            scope=digest(["CSB1",flip,SOURCE,keys])
            fields={"rider":keys.index("registered"),"calendar":"green" if flip else "amber",
                    "window":"wide" if flip else "narrow"}
            for regime in ("available","calendar-withheld"):
                for arm in ("myopic","exact"):
                    trace=[]; bought={}; out=[]
                    def broker(msg):
                        assert not out
                        if msg["op"]=="buy":
                            k=msg["key"]
                            assert k in fields and k not in bought and len(bought)<2 and msg["scope"]==scope
                            value=dict(key=k,scope=scope,value=fields[k]) if not (regime=="calendar-withheld" and k=="calendar") else False
                            bought[k]=1
                            trace.append([msg,value])
                            return value
                        assert msg["op"]=="commit"
                        out.append(msg)
                        trace.append([msg,None])
                        return None
                    iso.child(dict(rows=[[int(r[k]) for k in keys] for r in train], dependencies=DEP,
                              menu=sorted(fields),scope=scope,arm=arm),broker)
                    fit,=out
                    assert fit["uses"]=={msg["key"]:v["value"] for msg,v in trace if msg["op"]=="buy" and v}
                    name=f"{flip}:{regime}:{arm}"
                    f=Path(tmp)/(name+".json"); f.write_text(canon(fit))
                    todo[name]=(f,trace,bought,keys,scope,fields)
        hh=[r for r in hour if r["yr"]=="1"]
        dd=[r for r in day if r["yr"]=="1"]
        refs=gold(hh,dd)
        outcomes={}
        other={"green":"amber","amber":"green","wide":"narrow","narrow":"wide"}
        for name,(f,trace,bought,keys,scope,fields) in todo.items():
            rows=defaultdict(dict); calendar={}
            for r in hh:
                dt=r["dteday"]
                rows[dt][int(r["hr"])]=[int(r[k]) for k in keys]
                dw=fields["calendar"] if r["workingday"]=="1" else other[fields["calendar"]]
                assert calendar.setdefault(dt,dw)==dw
            bands={fields["window"]:(0,1,2),other[fields["window"]]:(21,22,23)}
            fit=json.loads(f.read_text())
            got,lower=evaluate(fit,scope,rows,calendar,bands)
            wrong,_=evaluate(fit,"wrong version",rows,calendar,bands)
            assert all(v=="refuse" for vals in wrong.values() for v in vals.values())
            status={}
            for k,ref in refs.items():
                assert set(got[k])==set(ref)
                c=Counter("refuse" if got[k][a]=="refuse" else "unknown-correct" if got[k][a]==ref[a]=="unknown"
                          else "exact" if got[k][a]==ref[a] else "wrong" for a in ref)
                status[k]={"calls":dict(c),"passes":c["exact"]>=(300 if k=="early-window" else len(ref)) and not(c["wrong"] or c["refuse"])}
            outcomes[name]=dict(ledger=bought,cost=sum(bought.values()),trace=trace,actual=got,summary=status,
                   new=sum(status[k]["passes"] for k in DEP),old=status["old-total"]["passes"],base_rows_called=lower,
                   artifact_bytes=len(f.read_bytes()),artifact_sha=digest(fit))
        return dict(source=SOURCE,development_rows=len(train),development_sha=digest([x["instant"] for x in train]),reference=refs,outcomes=outcomes)

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
