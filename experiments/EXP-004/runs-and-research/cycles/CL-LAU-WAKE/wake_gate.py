"""Event dispatch over actual persisted gap records. Provider and local DB scope are separate."""
import hashlib
import json
import sqlite3

def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))
def hashrow(row):
    return hashlib.sha256(enc(row).encode()).hexdigest()

SCHEMA="""
CREATE TABLE raw(k TEXT PRIMARY KEY,port TEXT,scope TEXT,until INT,receipt INT,digest TEXT);
CREATE TABLE gaps(port TEXT,scope TEXT,until INT,k TEXT,receipt INT,digest TEXT,PRIMARY KEY(port,scope,until,k));
CREATE TABLE closed(k TEXT PRIMARY KEY,early INT,late INT);
CREATE TABLE events(id TEXT PRIMARY KEY, digest TEXT NOT NULL);
"""

def connect(path):
    c=sqlite3.connect(path, isolation_level=None)
    c.row_factory=sqlite3.Row
    return c

def seed(path,arm,records):
    c=connect(path)
    try:
        c.executescript(SCHEMA)
        c.execute("BEGIN IMMEDIATE")
        if arm=="ordinary":
            c.execute("CREATE INDEX ordinary_reverse ON raw(port,scope,until,k,receipt,digest)")
        for output in records:
            receipt=output["receipt"]
            row,=output["records"]
            k,port,scope,end=[row[a] for a in ("k","port","scope","until")]
            digest=hashrow(row)
            c.execute("INSERT INTO raw VALUES(?,?,?,?,?,?)",(k,port,scope,end,receipt,digest))
            if arm=="candidate":
                c.execute("INSERT INTO gaps VALUES(?,?,?,?,?,?)",(port,scope,end,k,receipt,digest))
        c.commit()
    finally:
        c.close()

def reopen_and_dispatch(path,arm,event,acquire):
    c=connect(path)
    vm=0
    def tick():
        nonlocal vm
        vm+=1
        return 0
    c.set_progress_handler(tick,1)
    try:
        c.execute("BEGIN IMMEDIATE")
        past=c.execute("SELECT digest FROM events WHERE id=?",(event["id"],)).fetchone()
        if past:
            c.rollback()
            return {"status":"duplicate" if past["digest"]==hashrow(event) else "conflict","records":[],"callbacks":vm}
        c.execute("INSERT INTO events VALUES(?,?)",(event["id"],hashrow(event)))
        if arm=="rebuild":
            v=list(c.execute("SELECT * FROM raw ORDER BY k"))
            scanned=len(v)
            v=[r for r in v if r["port"]==event["port"] and r["scope"]==event["scope"] and r["until"]>=event["when"]]
        else:
            table="gaps" if arm=="candidate" else "raw"
            v=list(c.execute("SELECT * FROM "+table+" WHERE port=? AND scope=? AND until>=? ORDER BY k",
                               (event["port"],event["scope"],event["when"])))
            scanned=len(v)
        actual=[]
        for r in v:
            if c.execute("SELECT 1 FROM closed WHERE k=?",(r["k"],)).fetchone():
                continue
            response=acquire(r["k"])
            if response["status"]=="ok":
                receipt=response["receipt"]
                c.execute("INSERT INTO closed VALUES(?,?,?)",(r["k"],r["receipt"],receipt))
                if arm=="candidate":
                    c.execute("DELETE FROM gaps WHERE k=? AND port=? AND scope=? AND until=?",
                              (r["k"],r["port"],r["scope"],r["until"]))
            actual.append({"key":r["k"],"early":r["receipt"],"early_digest":r["digest"],
                           "used_persisted_gap":arm=="candidate","response":response})
        c.commit()
        return {"status":"closed","records":actual,"scanned_or_returned":scanned,"callbacks":vm}
    finally:
        c.close()
