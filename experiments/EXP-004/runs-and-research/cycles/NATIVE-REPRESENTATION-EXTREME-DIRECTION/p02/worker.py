"""Cold process: only receives file path, hash, scope and independent queries."""
import hashlib,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from codec import decode,answer
q=json.load(sys.stdin);f=Path(sys.argv[1])
with f.open("rb") as h:
 n=f.stat().st_size;data=os.pread(h.fileno(),n,0)
assert len(data)==n and hashlib.sha256(data).hexdigest()==q["sha"]
rows=decode(data,q["scope"]);res={}
for k,v in q["queries"].items():
 p=[[float.fromhex(t) for t in pair] for pair in v]
 res[k]=answer(p,rows.get(int(k)) if rows else None)
print(json.dumps(dict(bytes=n,outputs=res),sort_keys=True,separators=(",",":")))
