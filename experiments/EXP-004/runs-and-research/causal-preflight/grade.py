"""Independent grading process: load the public source into SQL and check path edges."""
import gzip,json,sqlite3,sys
from pathlib import Path
from graph import PIN
family, root=sys.argv[1:]
db=sqlite3.connect(":memory:")
db.execute("create table edge (a int, b int, primary key (a,b)) without rowid")
with gzip.open(Path(root)/PIN[family][0],"rt") as f:
    for line in f:
        if not line.strip() or line.startswith("#"): continue
        a,b=map(int,line.split())
        db.execute("insert or ignore into edge values (?,?)",(a,b))
        if family=="grqc": db.execute("insert or ignore into edge values (?,?)",(b,a))
def grade(x):
    start,target,path=x
    if path is None: return "reject"
    if len(path)!=3 or path[0]!=start or path[-1]!=target: return "wrong"
    return "pass" if all(db.execute("select 1 from edge where a=? and b=?",(a,b)).fetchone()
                       for a,b in zip(path,path[1:])) else "wrong"
for line in sys.stdin:
    print(json.dumps([grade(x) for x in json.loads(line)]))
