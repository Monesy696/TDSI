import bz2,hashlib,json
from pathlib import Path
CAP=48
ALLOWED=tuple([*range(32,127),*range(0xA0,0x250),*range(0x300,0x370),*range(0x1100,0x1200)])
ARMS=("saved-certified","ordinary-icu","buffer-all","unsafe-chunks")
FILE="/usr/share/unicode/NormalizationTest.txt.bz2"
ARCH="d63045b8ece9bb9fda6cfefa03abd591692bc2ba7f6dc646ec9af25534f51cc2"
PRIOR="a9fb9d1e3530e6936c2228f5d73b4f1c539873e279129790a767e906fff41404"
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sh(x):return hashlib.sha256(x).hexdigest()
def corpus():
    b=Path(FILE).read_bytes();assert sh(b)==ARCH
    vocab=set(ALLOWED);pool={}; held={"hangul":[],"other":[]}
    for ln in bz2.decompress(b).decode().splitlines():
        v=ln.split("#",1)[0].strip()
        if not v or v.startswith("@"):continue
        a,key,nfd,*_=[tuple(int(x,16) for x in q.split()) for q in v.split(";")[:5]]
        if key in pool:continue
        pool[key]=nfd
    for key,nfd in pool.items():
        if len(nfd)<2 or len(nfd)>16 or not set(nfd)<=vocab:continue
        if int(sh(wire(key))[:8],16)%32==0:continue
        cls="hangul" if any(0x1100<=i<0x1200 for i in nfd) else "other"
        held[cls].append((sh(b"independent-online-v1"+wire(key)),key,nfd))
    out={}
    for k,v in held.items():
        for i,(_,key,nfd) in enumerate(sorted(v)[:12]):
            out[f"{k}-{i}"]=dict(chunks=["prefix/;"]+[chr(x) for x in nfd],mode="held",official=list(key))
    # Same-class varying marks challenge both raw and compressed finite carry. Lower-class suffix arrives late.
    source=[0x300,0x301,0x302,0x303,0x304,0x305,0x306,0x307,0x308,0x309,0x30a,0x30b]
    points=[chr(source[b%len(source)]) for i in range(8) for b in hashlib.sha256(f"carry-{i}".encode()).digest()]
    out["long-carry"]=dict(chunks=["Long;","Q"]+["".join(points[i:i+8]) for i in range(0,len(points),8)]+["\u0316"],mode="cap")
    out["late-reorder"]=dict(chunks=["Late;","Q","\u0315","\u0300","Z"],mode="late")
    out["out-of-scope"]=dict(chunks=["r","\u03a1","F"],mode="scope")
    out["stale-authority"]=dict(chunks=["A","\u030A","X"],mode="version")
    return out
