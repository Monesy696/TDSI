"""Independent SQLite recheck of scoped source access; no learner fitted."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3

P=Path(__file__).resolve().parent/"data"
m=json.loads((P/"ACCESSION.json").read_text())
raw=gzip.decompress(base64.b64decode(b"".join(f.read_bytes() for f in sorted(P.glob("projection.b64.*")))))
assert hashlib.sha256(raw).hexdigest()==m["projection_sha"]
d=json.loads(raw)["tables"]
db=sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE f(m,id,x,d,t,c,u,l);
CREATE TABLE w(m,id,x,u,l,y,v);
CREATE TABLE p(id,t,y,a,e,s);
CREATE UNIQUE INDEX good_w ON w(x,u);
CREATE UNIQUE INDEX good_p ON p(t);
""")
for label in ("weather","flights"):
    table,n=("w",7) if label=="weather" else ("f",8)
    for mth,column in d[label].items():
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?'*n)})",[(int(mth),*r) for r in column])
db.executemany("INSERT INTO p VALUES (?,?,?,?,?,?)",d["planes"])
assert db.execute("SELECT COUNT(*) FROM f").fetchone()==(576,)
ref=db.execute("""SELECT f.m,count(w.id),count(p.id),count(*) FROM f LEFT JOIN w
               ON f.x=w.x AND f.u=w.u LEFT JOIN p ON f.t=p.t GROUP BY f.m""").fetchall()
bad=db.execute("SELECT m,x,l,count(*) FROM w GROUP BY m,x,l HAVING COUNT(*)>1 ORDER BY x").fetchall()
assert [(x[0],x[1]) for x in ref]==[(int(k),v) for k,v in sorted(m["projection_weather_join_match"].items(),key=lambda t:int(t[0]))]
assert [(x[1],x[2],x[3]) for x in bad]==[(b["station"],b["local"],b["count"]) for b in m["duplicate_local"]]
print(json.dumps(dict(scoped_sql_counts=ref,duplicate_local_key_groups=bad,projection_sha=m["projection_sha"]),indent=2,sort_keys=True))
