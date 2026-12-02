from datetime import datetime, timezone
import hashlib,json,os,re,struct,subprocess
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path("/usr/share/zoneinfo")
T0,T1=2013,2021
DEV_MOD=4
THRESHOLDS=(96,192,384)
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def ep(y):return int(datetime(y,1,1,tzinfo=timezone.utc).timestamp())
def off(zone,t):
    u=datetime.fromtimestamp(t,timezone.utc).astimezone(zone).utcoffset()
    return int(u.total_seconds())
def header(b,p):
    assert b[p:p+4]==b"TZif"
    return b[p+4:p+5],struct.unpack_from(">6I",b,p+20)
def lblock(c,w):
    u,s,l,k,t,ch=c
    return 44+k*(w+1)+6*t+ch+l*(w+4)+u+s
def offsets(b):
    v,c=header(b,0); p=0; width=4
    if v in (b"2",b"3",b"4"):p=lblock(c,4); _,c=header(b,p);width=8
    _,_,_,count,types,_=c
    pos=p+44
    stamp=struct.unpack_from(">"+("q" if width==8 else "i")*count,b,pos)
    j=pos+width*count
    tt=b[j:j+count]
    values=[struct.unpack_from(">i",b,j+count+6*i)[0] for i in range(types)]
    return {t:values[i] for t,i in zip(stamp,tt)}, v.decode("ascii","replace")
def odecode(a):
    assert re.fullmatch(r"[+-](?:[0-9]{2}){1,3}",a),a
    v=[int(a[i:i+2]) for i in range(1,len(a),2)]+[0,0]
    return (-1 if a[0]=="-" else 1)*(v[0]*3600+v[1]*60+v[2])
def zd(z,lo,hi):
    out=subprocess.check_output(["zdump","-i","-c",f"{lo},{hi}",z],
        env={"PATH":"/usr/bin:/usr/sbin","LC_ALL":"C","TZDIR":str(ROOT)},timeout=5)
    lines=[l.split() for l in out.decode().splitlines() if l and not l.startswith("TZ=")]
    assert lines[0][:2]==["-","-"]
    prev=odecode(lines[0][2]);first=prev; ret=[]
    for day,clock,offset,*_ in lines[1:]:
        x=odecode(offset); ts=clock.split(":")
        y,m,d=map(int,day.split("-"))
        h,mi,s=(list(map(int,ts))+[0,0])[:3]
        t=int(datetime(y,m,d,h,mi,s,tzinfo=timezone.utc).timestamp())-x
        if prev!=x:ret.append([t,prev,x])
        prev=x
    return ret,len(out),first
def run():
    ztable=(ROOT/"zone1970.tab").read_bytes()
    names=sorted({ln.split()[2].decode() for ln in ztable.splitlines() if ln and not ln.startswith(b"#")})
    dev=[];unread=[]
    for n in names:
        h=int(sha(n.encode())[:8],16)
        (dev if h%DEV_MOD==0 else unread).append(n)
    rows={}
    for n in dev:
        p=ROOT/n
        data=p.read_bytes()
        binary,v=offsets(data)
        with p.open("rb") as stream: zone=ZoneInfo.from_file(stream,key=n)
        observed,bytes_full,first=zd(n,T0,T1)
        assert first==off(zone,ep(T0))
        local=[]
        for t,a,b in observed:
            assert off(zone,t-1)==a and off(zone,t)==b,(n,t,a,b)
            if t in binary:assert binary[t]==b
            local.append([t,a,b,b-a,t in binary])
        for t,a in binary.items():
            if ep(T0)<t<ep(T1) and off(zone,t-1)!=a:
                assert [t,off(zone,t-1),a] in observed,(n,t)
        years=[]
        for y in range(T0,T1):
            a,b=off(zone,ep(y)),off(zone,ep(y+1))
            ev=[r for r in local if ep(y)<r[0]<ep(y+1)]
            years.append([y,a,b,len(ev),a==b and bool(ev)])
        narrow,bytes_year,_=zd(n,2016,2017)
        rows[n]=dict(source=sha(data),source_bytes=len(data),version=v,
            full_native_bytes=bytes_full,native_2016_bytes=bytes_year,events=local,years=years,
            native_2016_count=len(narrow))
    info=(ROOT/"tzdata.zi").open("r").readline().strip()
    return dict(info=info,tab_sha=sha(ztable),total_zones=len(names),unopened_names_count=len(unread),
                unopened_ids_sha=sha(wire(unread)),thresholds=THRESHOLDS,dev=rows,
                zdump=subprocess.check_output(["zdump","--version"],text=True).splitlines()[0])
if __name__=="__main__": print(wire(run()).decode())
