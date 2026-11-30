import argparse,datetime as dt,hashlib,json,os,re,subprocess,tarfile
from pathlib import Path
from zoneinfo import ZoneInfo
ZIP={
 '2024b':'70e754db126a8d0db3d16d6b4cb5f7ec1e04d5f261255e4558a67fe92d39e550',
 '2025a':'4d5fcbc72c7c450ebfe0b659bd0f1c02fbf52fd7f517a9ea13fe71c21eb5f0d0',
 '2025b':'11810413345fc7805017e27ea9fa4885fd74cd61b2911711ad038f5d28d71474'
}
FILES='africa antarctica asia australasia europe northamerica southamerica etcetera backward'.split()
CASES=[('America/Asuncion',2025,'2024b','2025a'),('America/Coyhaique',2025,'2025a','2025b'),
       ('America/Santiago',2025,'2025a','2025b'),('Asia/Tehran',1978,'2025a','2025b'),
       ('Asia/Manila',1978,'2024b','2025a'),('Asia/Tokyo',2025,'2024b','2025a'),
       ('Asia/Tokyo',2025,'2025a','2025b')]
UTC=dt.timezone.utc
def sha(b):return hashlib.sha256(b).hexdigest()
def call(args,**kwargs):
    return subprocess.check_output(args,text=True,stderr=subprocess.PIPE,timeout=12,
                                   env={**os.environ,'LC_ALL':'C',**kwargs}).strip()
def yoff(zone,t):
    return int(dt.datetime.fromtimestamp(t,UTC).astimezone(zone).utcoffset().total_seconds())
def coff(path,t):
    raw=call(['date','-d',f'@{t}','+%::z'],TZ=':'+str(path))
    assert re.fullmatch(r'[+-]\d{2}:\d{2}:\d{2}',raw),raw
    h,m,s=map(int,raw[1:].split(':'))
    return (1 if raw[0]=='+' else -1)*(3600*h+60*m+s)
def zedges(path,year):
    raw=call(['zdump','-V','-c',f'{year},{year+1}',str(path)]).splitlines()
    events=[]
    for line in raw:
        before,right=line.split(' UT = ')
        t=int(dt.datetime.strptime(before[len(str(path)):].strip(),'%a %b %d %H:%M:%S %Y').replace(tzinfo=UTC).timestamp())
        v=int(right.rsplit('gmtoff=',1)[1])
        events.append((t,v))
    assert len(events)%2==0
    out=[]
    for (ta,a),(tb,b) in zip(events[::2],events[1::2]):
        assert tb==ta+1
        if a!=b: out.append((tb,a,b))
    return out
def preimage(zone,wall):
    d=dt.datetime.fromtimestamp(wall,UTC).replace(tzinfo=None)
    out=set()
    for fold in (0,1):
        x=d.replace(tzinfo=zone,fold=fold)
        t=int(x.timestamp())
        if dt.datetime.fromtimestamp(t,UTC).astimezone(zone).replace(tzinfo=None)==d:
            out.add(t)
    return sorted(out)
def run(src,work):
    assert work.is_dir() and not list(work.iterdir())
    for v,h in ZIP.items():
        path=src/(v+'.tgz')
        assert sha(path.read_bytes())==h
        d=work/v;d.mkdir()
        with tarfile.open(path) as archive:
            for name in FILES:
                f=archive.getmember(name)
                assert f.isfile() and f.size<2_000_000
                (d/name).write_bytes(archive.extractfile(f).read())
        call(['zic','-b','fat','-d',str(d/'zones'),*(str(d/name) for name in FILES)])
    cache={}
    count=0
    inv_count=0
    rows=[]
    for name,year,old,new in CASES:
        parts={}
        edge_times=set()
        offsets=set()
        wall_probes=set()
        for v in (old,new):
            path=work/v/'zones'/name
            if not path.is_file():
                parts[v]=None
                continue
            with path.open('rb') as f: z=ZoneInfo.from_file(f)
            if (v,name,year) not in cache:
                cache[v,name,year]=zedges(path,year)
            edges=cache[v,name,year]
            offsets.add(yoff(z,int(dt.datetime(year,1,1,tzinfo=UTC).timestamp())))
            for t,a,b in edges:
                edge_times.update((t-1,t))
                offsets.update((a,b))
                wall_probes.add(t+(a+b)//2)
                assert (yoff(z,t-1),yoff(z,t))==(a,b)
            parts[v]=(path,z,edges)
        ts=edge_times|{int(dt.datetime(year,m,d,12,tzinfo=UTC).timestamp()) for m in range(1,13) for d in (1,15)}
        per={}
        for v,item in parts.items():
            if item is None:
                per[v]=None
                continue
            path,z,edges=item
            audit=[]
            for t in sorted(ts):
                a=yoff(z,t);b=coff(path,t);count+=1
                assert a==b,(name,v,t,a,b)
                audit.append([t,a,b])
            wall=[]
            for w in sorted(wall_probes):
                a=preimage(z,w)
                b=sorted(w-k for k in offsets if coff(path,w-k)==k)
                assert a==b,(name,v,w,a,b)
                wall.append([w,a,b]);inv_count+=1
            per[v]={'tzif_sha256':sha(path.read_bytes()),'events':edges,'points':audit,'wall_preimages':wall}
        a,b=per[old],per[new]
        diffs=None if a is None or b is None else [[t,x,y] for (t,x,_),(t2,y,_) in zip(a['points'],b['points']) if x!=y]
        changes=None if a is None or b is None else [[t,x,y] for (t,x,_),(t2,y,_) in zip(a['wall_preimages'],b['wall_preimages']) if x!=y]
        if a is not None and b is not None:
            assert [t[0] for t in a['points']]==[t[0] for t in b['points']]
        rows.append(dict(zone=name,year=year,old=old,new=new,results=per,
                         differing_points=diffs,differing_local_inverse=changes))
    return dict(archives=ZIP,point_agreements=count,inverse_agreements=inv_count,rows=rows,
                versions={k:call([k,'--version']).splitlines()[0] for k in ('zic','zdump','date')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archives',type=Path);p.add_argument('empty_work',type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.archives.resolve(),a.empty_work.resolve()),sort_keys=True,separators=(',',':')))
