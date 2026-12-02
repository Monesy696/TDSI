"""Independent initial role check, restricted to development receipts only."""
import json,sys,sqlite3
from contract import sha,wire
r=json.load(sys.stdin)
p=r["prepared"]; imp=p["impl"]; rows=r["rows"]
assert sha(rows)==imp["source"]
with sqlite3.connect(":memory:") as q:
    q.execute("create table pairs(a,b)")
    q.executemany("insert into pairs values(?,?)",rows)
    answer={}
    for x,y in q.execute("select distinct a,b from pairs order by a,b"):
        answer.setdefault(x,[]).append(y)
    assert answer==p["old"]
print(wire(dict(bind=sha(imp),development_keys=len(answer),development_rows=len(rows))).decode())
