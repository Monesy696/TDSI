import base64
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sqlite3
import time

LIMIT=10_000_000
WIRE=16*1024*1024
SOURCE="3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187"


def encode(x):
    return json.dumps(x,separators=(",",":"),sort_keys=True).encode()


def digest(x):
    return hashlib.sha256(x).hexdigest()


class Meter:
    def __init__(self):
        self.vm=0
        self.sql=0
        self.wire=0
        self.markers=[]

    def open(self):
        d=sqlite3.connect(":memory:",isolation_level=None)
        d.set_progress_handler(self.step,1)
        d.set_trace_callback(self.statement)
        return d

    def step(self):
        self.vm+=1
        return self.vm>LIMIT

    def statement(self,_):
        self.sql+=1

    def record(self,label):
        self.markers.append(dict(label=label,vm=self.vm,trace=self.sql,wire=self.wire))

    def transfer(self,raw):
        if self.wire+len(raw)>WIRE:
            raise RuntimeError("wire cap")
        self.wire+=len(raw)
        return json.loads(raw)


def create(d):
    d.execute("CREATE TABLE t(p INTEGER,x INTEGER,v INTEGER,PRIMARY KEY(p,x)) WITHOUT ROWID")


def read(d):
    return d.execute("SELECT p,x,v FROM t ORDER BY p,x").fetchall()


def basis(d, rows):
    create(d)
    fill(d,rows)


def fill(d, rows):
    d.executemany("INSERT INTO t VALUES(?,?,?)",rows)


def apply(d, packet, epoch, parent, mode):
    if packet["parent"]!=parent or packet["epoch"]!=epoch:
        raise ValueError("binding")
    rows=packet["rows"]
    if mode=="journal" and ([x[0] for x in rows]!=list(range(1,packet["count"]+1))):
        raise ValueError("gap")
    d.execute("BEGIN")
    if mode=="snapshot":
        d.execute("DELETE FROM t")
        fill(d,rows)
    else:
        d.executemany("UPDATE t SET v=? WHERE p=? AND x=?",
                      [(v,p,x) for _,p,x,v in rows])
    d.execute("COMMIT")


def run(rows, n, mode):
    start=time.monotonic()
    cpu=time.process_time()
    m=Meter()
    db=m.open()
    replicas=[m.open(),m.open()]
    basis(db,rows)
    for c in replicas:
        basis(c,rows)
    if mode=="journal":
        db.execute("CREATE TABLE log(seq INTEGER PRIMARY KEY,p INTEGER,x INTEGER,v INTEGER)")
        db.execute("CREATE TRIGGER capture AFTER UPDATE OF v ON t "
                   "WHEN OLD.v<>NEW.v BEGIN INSERT INTO log(p,x,v) VALUES(NEW.p,NEW.x,NEW.v); END")
    m.record("cold")
    parent=digest(encode(rows))
    releases=[]
    for epoch in (1,2):
        keys=[r[:2] for r in rows[(epoch-1)*n:epoch*n]]
        db.execute("BEGIN")
        if mode=="journal":
            db.execute("DELETE FROM log")
        db.execute("SAVEPOINT undone")
        db.execute("UPDATE t SET v=0 WHERE p=? AND x=?",rows[-1][:2])
        db.execute("ROLLBACK TO undone")
        db.execute("RELEASE undone")
        db.executemany("UPDATE t SET v=0 WHERE p=? AND x=?",keys)
        db.execute("COMMIT")
        m.record(f"mutation:{epoch}")
        if mode=="journal":
            payload=db.execute("SELECT seq,p,x,v FROM log ORDER BY seq").fetchall()
            count=db.execute("SELECT count(*) FROM log").fetchone()[0]
        else:
            payload=read(db)
            count=len(payload)
        raw=encode(dict(epoch=epoch,parent=parent,rows=payload,count=count))
        m.record(f"publish:{epoch}")
        negative=[]
        if mode=="journal":
            good=json.loads(raw)
            for label,bad in (("epoch",dict(good,epoch=0)),
                              ("parent",dict(good,parent="0"*64)),
                              ("omission",dict(good,rows=good["rows"][:-1]))):
                before=replicas[0].total_changes
                try:
                    apply(replicas[0],bad,epoch,parent,mode)
                except ValueError as e:
                    negative.append((label,str(e),replicas[0].total_changes-before))
                else:
                    raise RuntimeError(f"incorrect acceptance: {label}")
        result=[]
        for i,c in enumerate(replicas):
            apply(c,m.transfer(raw),epoch,parent,mode)
            m.record(f"consume:{epoch}:{i}")
            c.set_progress_handler(None,0)
            c.set_trace_callback(None)
            result.append(digest(encode(read(c))))
            c.set_progress_handler(m.step,1)
            c.set_trace_callback(m.statement)
        releases.append(dict(packet=raw.decode(),replica_state=result,negative=negative))
        parent=digest(raw)
    for d in [db,*replicas]:
        d.close()
    return dict(releases=releases,ledger=m.markers,usage=dict(vm=m.vm,trace=m.sql,wire=m.wire),
                physical=dict(wall_s=time.monotonic()-start,cpu_s=time.process_time()-cpu,
                              process_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def main():
    root=Path(__file__).resolve().parent.parent
    raw=gzip.decompress(base64.b64decode((root/"C24-catalog-transfer/data/music.json.gz.b64").read_bytes()))
    assert digest(raw)==SOURCE
    rows=[(*x,1) for x in sorted(json.loads(raw)["entry"])]
    assert len(rows)==len(set(rows))==8715
    data={}
    for label,n in (("sparse",4),("wide",2048)):
        data[label]={mode:run(rows,n,mode) for mode in ("snapshot","journal")}
    print(json.dumps(dict(sqlite=sqlite3.sqlite_version,source=SOURCE,data=data),
                     separators=(",",":"),sort_keys=True))


if __name__=="__main__":
    main()
