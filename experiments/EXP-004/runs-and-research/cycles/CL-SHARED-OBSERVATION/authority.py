"""Host registry author and private answer key. No imports in isolated worker."""
from fractions import Fraction
from importlib.util import spec_from_file_location,module_from_spec
from itertools import combinations
from pathlib import Path
import hashlib
import json
import sqlite3

HERE=Path(__file__).resolve().parent
s=spec_from_file_location("data",HERE/"gap-preflight.py")
data=module_from_spec(s)
s.loader.exec_module(data)
FIELD={"L":"lifeExp","G":"gdpPercap","P":"pop"}
PERMUTED=["gdpPercap","pop","lifeExp"]
WINDOWS=[(1952,1957),(1957,1967),(1962,1977),(1972,1987),
         (1982,1997),(1987,2002),(1992,2007),(1952,2007)]
PROFILE={2:{"p0":2,"p1":5,"p2":7},3:{"p3":3,"p4":6,"p5":4}}

def sign(x):
    return (x>0)-(x<0)
def profile_metric(profile):
    return ("L","G")[hashlib.sha256(("EXP004-M02-PROFILE-20261130:"+profile).encode()).digest()[0]%2]
def sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def load_panel():
    rows=data.source()
    parts=data.partition(rows)
    ids={r["country"]:hashlib.sha256(("M02-panel:"+r["country"]).encode()).hexdigest()[:12] for r in rows}
    assert len(set(ids.values()))==142
    panel={ids[c]:{} for c in ids}
    for r in rows:
        panel[ids[r["country"]]][r["year"]]=r
    return panel,[[ids[c] for c in part] for part in parts]
def anonymous(panel, subjects):
    return {c:{y:[row[f] for f in PERMUTED] for y,row in panel[c].items()} for c in subjects}

def registry():
    db=sqlite3.connect(":memory:")
    counts=0
    def tick():
        nonlocal counts
        counts+=1
    db.set_progress_handler(tick,1)
    db.executescript("""
      CREATE TABLE registry(k TEXT PRIMARY KEY,a INT,b INT);
      CREATE TABLE journal(k TEXT PRIMARY KEY,a INT,b INT);
      CREATE TRIGGER record_change AFTER UPDATE ON registry WHEN OLD.a <> NEW.a OR OLD.b <> NEW.b
      BEGIN INSERT INTO journal VALUES (NEW.k,NEW.a,NEW.b); END;
    """)
    db.executemany("INSERT INTO registry VALUES (?,?,?)",[(f"{t}:{w}",a,b) for t in FIELD for w,(a,b) in enumerate(WINDOWS)])
    db.commit()
    full,delta,ops={},{},{}
    changes={2:[(1957,1977,"L:2"),(1982,2002,"G:5")],
             3:[(1967,1987,"G:3"),(1987,2007,"L:6")]}
    for epoch in (1,2,3):
        before=counts
        parent=sha({k:[a,b] for k,a,b in full[epoch-1,"publisher"]}) if epoch>1 else None
        if epoch>1:
            with db:
                db.execute("DELETE FROM journal")
                db.executemany("UPDATE registry SET a=?,b=? WHERE k=?",changes[epoch])
                # An actual write to rollback must not appear as a committed journal record.
                db.execute("SAVEPOINT interrupted")
                db.execute("UPDATE registry SET a=1957 WHERE k='G:7'")
                db.execute("ROLLBACK TO interrupted")
                db.execute("RELEASE interrupted")
            changed=[list(x) for x in db.execute("SELECT * FROM journal ORDER BY k")]
            assert len(changed)==2
            delta[epoch,"publisher"]=[dict(e=epoch,parent=parent,n=len(changed)),*changed]
        full[epoch,"publisher"]=[list(x) for x in db.execute("SELECT * FROM registry ORDER BY k")]
        if epoch>1:
            old={k:[a,b] for k,a,b in full[epoch-1,"publisher"]}
            actual={k:[a,b] for k,a,b in full[epoch,"publisher"]}
            assert {k:actual[k] for k in actual if actual[k]!=old[k]} == {k:[a,b] for k,a,b in changed}
        ops[epoch]=counts-before
    db.close()
    return full,delta,ops

def cmp(panel,reg,t,w,left,right):
    lo,hi=reg[f"{t}:{w}"]
    f=FIELD[t]
    # Independent oracle: cross products on exact rational source values (no learner division).
    h1=Fraction(panel[left][str(hi)][f]); l1=Fraction(panel[left][str(lo)][f])
    h2=Fraction(panel[right][str(hi)][f]); l2=Fraction(panel[right][str(lo)][f])
    return sign(h1*l2-h2*l1)

def select(part,salt,n):
    return sorted(combinations(part,2),key=lambda x:sha([salt,*x]))[:n]

def inputs(panel,parts,full,masked):
    learn = {}
    for t in ("L","G"):
        learn[1,"source:"+t]=[{"metric":t,"slot":PERMUTED.index(FIELD[t])}]
    menu={}
    subjects={}
    for e in (1,2,3):
        menu[e]={}
        reg={k:[a,b] for k,a,b in full[e,"publisher"]}
        for p,w in PROFILE.get(e,{}).items():
            proposed=select(parts[1],"menu:"+p,24) if not (masked and p=="p5") else []
            menu[e][p]=[w,[]]
            for idx,(l,r) in enumerate(proposed):
                key=f"{p}:{idx}"
                menu[e][p][1].append([key,l,r])
                learn[e,key]=[{"profile":p,"pair":[l,r],"label":cmp(panel,reg,profile_metric(p),w,l,r)}]
        subjects[e]=sorted({s for _,batch in menu[e].values() for _,l,r in batch for s in (l,r)})
    return learn,menu,subjects

def tasks(e,part):
    old=[[k,c,e] for k in ("L:0","G:2","P:7","L:2","G:3","L:6") for c in part[:12]]
    old += [[k,c,e-1] for k in ("L:2","P:7") for c in part[:4]]
    new=[[p,w,l,r] for born, profiles in PROFILE.items() if born<=e
         for p,w in profiles.items() for l,r in select(part,"holdout:"+p,16)]
    return old,new

def score(panel,rows,test):
    reg={k:[a,b] for k,a,b in rows}
    expected={}
    for key,c,v in test["old"]:
        y=None
        if v==test["e"]:
            a,b=reg[key]
            f=FIELD[key[0]]
            v1=Fraction(panel[c][str(a)][f]); v2=Fraction(panel[c][str(b)][f])
            y=(v2-v1)/v1
        expected[f"old:{key}:{c}:{v}"]=[y.numerator,y.denominator] if y is not None else None
    for p,w,l,r in test["new"]:
        expected[f"new:{p}:{l}:{r}"]=cmp(panel,reg,profile_metric(p),w,l,r)
    return expected
