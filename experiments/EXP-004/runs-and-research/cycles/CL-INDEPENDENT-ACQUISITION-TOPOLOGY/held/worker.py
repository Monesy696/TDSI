import hashlib,json,os,struct,sys,zlib
from pathlib import Path
from spec import wire,RELEASE
def seg(bounds,packed):
    left,right=bounds; raw=bytes.fromhex(packed)
    q=raw[1:] if raw[0]==0 else zlib.decompress(raw[1:])
    start,n=struct.unpack_from(">iH",q); assert len(q)==6+8*n
    rows=[]; cursor=left
    for i in range(n):
        dt,new=struct.unpack_from(">Ii",q,6+8*i)
        assert cursor<left+dt<right
        rows.append([cursor,left+dt,start]);cursor=left+dt;start=new
    return rows+[[cursor,right,start]]
def merge(items):
    z=[]
    for a,b in sorted(items):
        if a>=b:continue
        if z and a<=z[-1][1]:z[-1][1]=max(z[-1][1],b)
        else:z.append([a,b])
    return z
def inverse(rows,win):
    return merge((max(l,a-o),min(h,b-o)) for l,h,o in rows for a,b in win)
def read(p,s):
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==s
    data=json.loads(raw);assert data["epoch"]==RELEASE
    return data
action=sys.argv[1]
req=json.load(sys.stdin);file=Path(req["file"])
if action=="compile":
    frame=req["frame"];assert frame["epoch"]==RELEASE
    val=dict(epoch=RELEASE,zone=frame["zone"],rows=seg(frame["bounds"],frame["packet"]))
    raw=wire(val)
    with file.open("wb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    result=dict(sha=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
else:
    data=read(file,req["sha"])
    A=inverse(data["rows"],req["A"])
    if action=="project":
        origin=data["rows"][0][2]
        rough=merge((l-origin,u-origin) for l,u in req["A"])
        result=dict(utc=A,disagreement=A!=rough,first_offset_utc=rough)
    elif action=="join":
        B=[];covers=[]
        for packet in req["receipts"]:
            if not req["unsafe"] and packet["epoch"]!=RELEASE:continue
            B.extend(seg(packet["bounds"],packet["packet"]));covers.append(packet["bounds"])
        joined=merge((max(a,c),min(b,d)) for a,b in A for c,d in inverse(B,req["B"]))
        full=all(any(c<=a and d>=b for c,d in merge(covers)) for a,b in A)
        result=dict(answer=joined if full or req["unsafe"] else None,full=full)
    else:raise ValueError(action)
print(wire(result).decode())
