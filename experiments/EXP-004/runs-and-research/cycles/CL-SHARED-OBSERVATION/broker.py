"""Narrow record release API. Host only; never import into a learner worker."""
from __future__ import annotations
import hashlib
import json
import sqlite3

def encode(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))

class Interrupted(Exception):
    """Controller-only test hook."""

class Meter:
    def __init__(self, db, full, delta, learn, *, epoch_cap, total_cap):
        self.db = db
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE state(epoch INTEGER NOT NULL, stage_cap INTEGER NOT NULL, total_cap INTEGER NOT NULL);
            CREATE TABLE source(epoch INTEGER, kind TEXT, subject TEXT, ordinal INTEGER, value TEXT,
                PRIMARY KEY(epoch, kind, subject, ordinal));
            CREATE TABLE spending(id INTEGER PRIMARY KEY, epoch INTEGER NOT NULL, kind TEXT NOT NULL,
                subject TEXT NOT NULL, cost INTEGER NOT NULL CHECK(cost > 0), bytes INTEGER NOT NULL,
                digest TEXT NOT NULL, UNIQUE(epoch, kind, subject));
            CREATE UNIQUE INDEX one_publication ON spending(epoch) WHERE kind IN ('full','delta');
            """)
            c.execute("INSERT INTO state VALUES(1,?,?)", (epoch_cap, total_cap))
            for k, source in (("full", full), ("delta", delta), ("learn", learn)):
                c.executemany("INSERT INTO source VALUES(?,?,?,?,?)",
                              [(e, k, s, i, encode(value)) for (e, s), values in source.items()
                               for i, value in enumerate(values)])

    def connect(self):
        return sqlite3.connect(self.db, timeout=3, isolation_level=None)

    def advance(self, epoch):
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("UPDATE state SET epoch=? WHERE epoch=?", (epoch,epoch-1)).rowcount != 1:
                raise ValueError("not-next-epoch")
            c.commit()

    def release(self, epoch, kind, subject, *, interrupt=False):
        # Only kind, subject and epoch come from a caller. Cost never comes from the caller.
        c = self.connect()
        try:
            c.execute("BEGIN IMMEDIATE")
            current, stage_cap, total_cap = c.execute("SELECT * FROM state").fetchone()
            deny = None
            if epoch != current:
                deny = "version"
            elif (kind in {"full", "delta"} and subject != "publisher") or kind not in {"full", "delta", "learn"}:
                deny = "menu"
            if deny is None and c.execute(
                "SELECT 1 FROM spending WHERE epoch=? AND ((? IN ('full','delta') AND kind IN ('full','delta')) OR (kind=? AND subject=?))",
                (epoch,kind,kind,subject)).fetchone():
                deny = "already-issued"
            if deny is None:
                n = c.execute("SELECT COUNT(*) FROM source WHERE epoch=? AND kind=? AND subject=?",
                              (epoch,kind,subject)).fetchone()[0]
                stage, total = c.execute("SELECT COALESCE(SUM(CASE WHEN epoch=? THEN cost ELSE 0 END),0), COALESCE(SUM(cost),0) FROM spending",(epoch,)).fetchone()
                if n == 0:
                    deny = "menu"
                elif n + total > total_cap:
                    deny = "total-cap"
                elif n + stage > stage_cap:
                    deny = "epoch-cap"
            if deny is not None:
                c.rollback()
                return {"status": deny}
            raw = [row[0] for row in c.execute(
                "SELECT value FROM source WHERE epoch=? AND kind=? AND subject=? ORDER BY ordinal", (epoch,kind,subject))]
            if len(raw) != n:
                raise RuntimeError("cardinality-changed")
            payload = [json.loads(v) for v in raw]
            wire = encode(payload).encode()
            digest = hashlib.sha256(wire).hexdigest()
            rid = c.execute("INSERT INTO spending(epoch,kind,subject,cost,bytes,digest) VALUES(?,?,?,?,?,?)",
                            (epoch,kind,subject,n,len(wire),digest)).lastrowid
            if interrupt:
                raise Interrupted()
            c.commit()
            return {"status": "ok", "receipt": rid, "records": payload}
        except Interrupted:
            c.rollback()
            return {"status": "interrupted"}
        finally:
            c.close()

    def statement(self):
        c = self.connect()
        try:
            return list(c.execute("SELECT * FROM spending ORDER BY id"))
        finally:
            c.close()
