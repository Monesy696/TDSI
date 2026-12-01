import sys,os,json,zlib,unicodedata as u
from pathlib import Path
from spec import CAP,ALLOWED,wire,sh
from icu import before,app
POLICY=sys.argv[1];f=Path(sys.argv[2]);profile=sys.argv[3]
data=f.read_bytes();assert sh(data)==sys.argv[4]
db=json.loads(data);assert db["ucd"]=="15.1.0" and db["icu"]==[16,0,0,0]
assert len(db["boundary"])==len(ALLOWED)
bits=dict(zip(ALLOWED,db["boundary"]))
def classify(ch):
    return bool(bits[ord(ch)]) if POLICY=="saved-certified" else before(ch)
def add(a,b):
    return u.normalize("NFC",a+b) if POLICY=="saved-certified" else app(a,b)
def pack(s):
    raw=s.encode("utf-8");z=zlib.compress(raw,9)
    return min((b"\0"+raw,b"\1"+z),key=len)
def unpack(p):
    return (p[1:] if p[0]==0 else zlib.decompress(p[1:])).decode()
store=b"\0"; seen=0
for ln in sys.stdin:
    req=json.loads(ln);c=req["chunk"]; end=req["end"]
    old=unpack(store); seen+=1
    row=dict(status="ok",emit="",carry=len(store),uncompressed=len(old.encode()))
    if profile!="current":
        row.update(status="version")
    elif any(ord(x) not in bits for x in c):
        row.update(status="scope")
    elif POLICY=="unsafe-chunks":
        row.update(emit=u.normalize("NFC",c),carry=0,uncompressed=0)
    elif end:
        row.update(emit=add(old,c),carry=0,uncompressed=0)
    else:
        q=[i for i,t in enumerate(c) if classify(t)] if POLICY!="buffer-all" else []
        if q:
            j=q[-1]; emit=add(old,c[:j]); carry=add("",c[j:])
        else:
            emit="";carry=add(old,c)
        p=pack(carry)
        row.update(attempt=len(p),attempt_uncompressed=len(carry.encode()))
        if len(p)>CAP:
            row.update(status="cap")
        else:
            store=p
            row.update(emit=emit,carry=len(store),uncompressed=len(carry.encode()))
    print(wire(row).decode(),flush=True)
    if row["status"]!="ok" or end:break
