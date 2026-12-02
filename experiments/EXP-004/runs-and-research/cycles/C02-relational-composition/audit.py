"""Recompute from raw JSON only, with relational algebra in SQLite."""
import hashlib
import json
import sqlite3
import sys
from collections import Counter

def relation(db,p):
    return {(x,z) for x,z in db.execute(
        "SELECT DISTINCT a.src,b.dst FROM edge a JOIN edge b ON a.dst=b.src WHERE a.name=? AND b.name=?",p)}

def audit(r):
    counts={}
    projected=zip(r["rows"],r["external"],strict=True)
    for row,(label,points) in projected:
        mode=row["public"]["mode"]
        counter=counts.setdefault(mode,Counter())
        counter[label]+=1
        spec=row["hidden_spec"]
        assert spec[0]=="and"
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE edge(name TEXT, src INTEGER, dst INTEGER)")
            db.executemany("INSERT INTO edge VALUES (?,?,?)",[
                (name,i,k) for name,adj in row["public"]["graph"].items()
                for i,adj_i in enumerate(adj) for k in adj_i])
            gold=set.intersection(*(relation(db,p) for p in spec[1:]))
            for x,observed in row["public"]["obs"]:
                assert {(x,z) for z in observed}=={(i,z) for i,z in gold if x==i}
            submission=row["submission"]
            if submission:
                reported={(x,z) for x,zs in enumerate(submission["rows"]) for z in zs}
                found=set.intersection(*(relation(db,p) for p in submission["expr"]))
                assert points==81 and (reported==found==gold)==(label=="valid")
            else: assert points==0 and label==row["terminal"]
    by_stage={}
    for arm,data in r["accounts"].items():
        stage=Counter()
        total=0
        for e in data["events"]:
            assert e["charged"]==(e["requested"] if e["allowed"] else 0)
            total+=e["charged"]
            assert e["after"]==total
            stage[e["kind"]]+=e["charged"]
        assert data["total"]==sum(stage.values())==total
        by_stage[arm]=dict(stage)
    for item in r["snapshot"]:
        row=next(x for x in r["sources"] if x["id"]==item["source"])
        digest=hashlib.sha256(json.dumps(row["events"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        assert [item["path"]]==row["accepted"]["expr"] and digest==item["trace"]
    return {"counts":counts,"costs":by_stage,"totals":{k:sum(v.values()) for k,v in by_stage.items()},
            "terminal_external_points":sum(v for _,v in r["external"])}

def load(name):
    with open(name) as f:
        return json.load(f)

if __name__=="__main__":
    a,b=map(load,sys.argv[1:])
    a.pop("physical")
    b.pop("physical")
    assert a==b
    print(json.dumps(audit(a),sort_keys=True,indent=2))
