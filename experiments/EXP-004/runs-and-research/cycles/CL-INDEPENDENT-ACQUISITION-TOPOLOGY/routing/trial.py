import base64,json,lzma,sys,tempfile,zlib,struct,os,subprocess
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))
from preflight import ep,odecode,wire,off
SHA="4def1ae98e542338d8218f753929da3404c300913dda60e15cb7a55af8d27548"

def merge(items):
    out=[]
    for a,b in sorted(items):
        if a>=b:continue
        if out and a<=out[-1][1]:out[-1][1]=max(b,out[-1][1])
        else:out.append([a,b])
    return out
def invert(rows,windows):
    return merge((max(a,l-o),min(b,u-o)) for a,b,o in rows for l,u in windows)
def intersection(p,q):
    return merge((max(a,c),min(b,d)) for a,b in p for c,d in q)
def transitions(lines):
    rows=[l.split() for l in lines.decode().splitlines() if l and not l.startswith("TZ=")]
    return odecode(rows[0][2]), rows[1:]
def acquire(z,l,h):
    raw=subprocess.check_output(["zdump","-i","-t",f"{l},{h}",z],
        env=dict(PATH="/usr/bin",LC_ALL="C",TZDIR="/usr/share/zoneinfo"),timeout=5)
    initial,seq=transitions(raw)
    rows=[];records=[];cursor=l;prev=initial
    for date,clock,text,*_ in seq:
        off0=odecode(text)
        y,m,d=map(int,date.split("-")); hh,mi,ss=(list(map(int,clock.split(":")))+[0,0])[:3]
        t=int(datetime(y,m,d,hh,mi,ss,tzinfo=timezone.utc).timestamp())-off0
        assert l<=t<h
        if off0==prev:continue
        if t>cursor:rows.append([cursor,t,prev])
        cursor=t;prev=off0
        if t==l:initial=off0
        else:records.append([t-l,off0])
    rows.append([cursor,h,prev])
    compact=struct.pack(">iH",initial,len(records))+b"".join(struct.pack(">Ii",*q) for q in records)
    return dict(bounds=[l,h],rows=rows,prices=[len(raw),len(zlib.compress(raw,9)),len(compact)],
                raw=base64.b64encode(raw).decode(),packet=compact.hex())
def by_minutes(key,windows):
    # Independent inverse method uses PEP 495 roundtrips of local labels.
    zone=ZoneInfo(key); ticks=set()
    for a,b in windows:
        for t in range(a,b,60):
            dt=datetime.fromtimestamp(t,timezone.utc).replace(tzinfo=None)
            for fold in (0,1):
                utc=dt.replace(tzinfo=zone,fold=fold).astimezone(timezone.utc)
                if utc.astimezone(zone).replace(tzinfo=None)==dt:ticks.add(int(utc.timestamp()))
    return ticks
def as_minutes(rows):
    return {t for a,b in rows for t in range(a,b,60)}
def partition(quotes,n, overhead):
    best=[(0,[])]+[(10**9,[]) for _ in range(n)]
    for j in range(1,n+1):
        best[j]=min((best[i][0]+min(quotes[f"{i}:{j-1}"]["prices"])+overhead,
                     best[i][1]+[[i,j-1]]) for i in range(j))
    return dict(total=best[-1][0],partition=best[-1][1])
def run(p):
    raw=lzma.decompress(base64.b64decode((ROOT/"results/primary.json.xz.b64").read_bytes()))
    assert sha256(raw).hexdigest()==SHA
    rows=json.loads(raw)["dev"]
    nat=sorted((z for z,v in rows.items() if sum(e[3]<0 for e in v["events"])>=4 
                and z!="America/New_York"),key=lambda z:sha256(z.encode()).digest())
    top=nat[:8]; twin=nat[8:16]
    assert len(twin)==8
    result={}
    for pair,(a,b) in enumerate(zip(top,twin)):
        v=rows[a]
        start=ep(2013); before=v["years"][0][1]
        seq=[]
        for ts,prior,after,*_ in v["events"]:
            assert before==prior and start<ts
            seq.append([start,ts,before]);start=ts;before=after
        seq.append([start,ep(2021),before])
        f=p/"inverter.json"
        buf=wire(dict(zone=a,source=v["source"],slices=seq))
        with f.open("wb") as of:
            of.write(buf);of.flush();os.fsync(of.fileno())
        verified=f.read_bytes();assert verified==buf
        got=json.loads(verified)
        folds=[t for t,_,_,d,_ in v["events"] if d<0]
        # Preflight worlds derived from observed A folds, intentionally not held.
        for label,chosen in (("single",folds[1:2]),("sparse",folds[1::2][:4])):
            windows=[]; windows_b=[]
            for t in chosen:
                fold=[e for e in v["events"] if e[0]==t][0]
                after=fold[2]
                mid=t+after+900
                windows.append([mid,mid+600])
                sb=t-2700
                center=sb+off(ZoneInfo(b),sb)
                windows_b.append([center-4200,center+4200])
            uv=invert(got["slices"],windows)
            assert len(uv)==2*len(chosen)
            assert as_minutes(uv)==by_minutes(a,windows)
            Q={}
            for i,(l,_) in enumerate(uv):
                for j in range(i,len(uv)):
                    Q[f"{i}:{j}"]=acquire(b,l,uv[j][1])
            minimum=partition(Q,len(uv),0)
            full_quote=Q[f"0:{len(uv)-1}"]
            sliced=[r for i,j in minimum["partition"] for r in Q[f"{i}:{j}"]["rows"]]
            hit=intersection(uv,invert(sliced,windows_b))
            also=intersection(uv,invert(full_quote["rows"],windows_b))
            truth=by_minutes(a,windows)&by_minutes(b,windows_b)
            assert hit==also and as_minutes(hit)==truth
            result[f"{pair}:{label}"]=dict(a=a,b=b,windows=windows,windows_b=windows_b,
                utc_a=uv,result=hit,a_source=v["source"],checkpoint_bytes=len(buf),checkpoint_sha=sha256(buf).hexdigest(),
                quotes=Q,opt_reply=minimum,opt_with_16b_request=partition(Q,len(uv),16))
    return dict(prior_sha=SHA,cases=result,removed_development_examples=["America/New_York","America/Chicago"])
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as q:print(wire(run(Path(q))).decode())
