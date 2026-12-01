import base64,datetime as d,hashlib,importlib.util,json,subprocess,sys,tarfile,tempfile,types
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
spec=importlib.util.spec_from_file_location('w10_tables',R/'cycles/COMPLEMENTARY-FORK-EVIDENCE/p01/run.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def release(src,v,name):
    with tarfile.open(src/(v+'.tgz')) as z:
        f=z.extractfile('zone1970.tab');assert f
        rows=[i for i in f.read().decode().splitlines() if i.split('\t')[2:3]==[name]]
    assert len(rows)<=1;return rows[0] if rows else None
def times(y,md):
    return [int(d.datetime(y,mo,day,12,tzinfo=d.timezone.utc).timestamp()) for mo,day in md]
def fixture(iso,src,out):
    zones=iso.HERE/'z';zones.mkdir();m.compile_zones(src,zones)
    names=('America/Santiago','America/Coyhaique')
    p1=zones/'2025a'/'zones'/names[0];p2=zones/'2025b'/'zones'/names[1]
    assert not (zones/'2025a'/'zones'/names[1]).exists()
    if out:
        out.mkdir();(out/'older').write_bytes(p1.read_bytes());(out/'newer').write_bytes(p2.read_bytes())
    def binary(v,n,p):return dict(epoch=v,zone=n,b64=base64.b64encode(p.read_bytes()).decode())
    def catalog(v,n):return dict(epoch=v,zone=n,line=release(src,v,n))
    oldproof=binary('2025a',names[0],p1);newproof=binary('2025b',names[1],p2)
    early=catalog('2025a',names[1]);current=catalog('2025b',names[1])
    assert early['line'] is None and current['line']
    old=times(2025,[(1,7),(3,7),(6,7),(9,7),(11,7)])
    test=[v for y in (2025,2026,2027) for v in times(y,[(i,k) for i in range(1,13) for k in (1,15)])]
    snap=iso.HERE/'m';data={}
    for a in ('typed','ordinary','no_wake','no_trigger','stale','blind'):
        ledger=[]
        def step(phase,packet,state=None):
            r=[]
            def handle(x):
                if x['op']!='observe':r.append(x);return
                assert not r and x['kind'] in packet and len(ledger)<4
                v=packet[x['kind']]
                cost=len(e(x))+len(e(v))+2;ledger.append(dict(phase=phase,req=x,reply=v,bytes=cost))
                assert sum(q['bytes'] for q in ledger)<=9000
                return v
            if state is not None:snap.write_bytes(e(state))
            iso.child(dict(phase=phase,arm=a,old=old,test=test if phase=='end' else []),handle,snap if state is not None else None)
            assert len(r)==1
            return r[0]
        before=step('first',{'old-offset':oldproof,'old-entry':early})['m']
        prove=step('end',{},before)
        with p1.open('rb') as f:
            z=ZoneInfo.from_file(f)
            assert prove['old']==[int(d.datetime.fromtimestamp(x,d.timezone.utc).astimezone(z).utcoffset().total_seconds()) for x in old]
        middle=step('meta',{'new-entry':early if a=='no_trigger' else current},before)['m']
        between=step('end',{},middle)
        assert middle['new'] is None
        late=step('late',{'new-offset':oldproof if a=='stale' else newproof},middle)['m']
        data[a]=dict(ledger=ledger,stages=[before['state'],middle['state'],late['state']],before=prove,between=between,
                     final=step('end',{},late),model_bytes=len(e(late)))
    return dict(rows=data,old_times=old,terminal_utc=test,actual_binary_bytes=[p1.stat().st_size,p2.stat().st_size],
                archive_digests={v:m.ZIP[v] for v in ('2025a','2025b')})
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('coygate');iso.__file__=str(G/'run.py')
    text=Path(iso.__file__).read_text()
    pattern='"--ro-bind","/usr","/usr","--symlink"';assert text.count(pattern)==1
    text=text.replace(pattern,'"--ro-bind","/usr","/usr","--tmpfs","/usr/share/zoneinfo","--symlink"')
    exec(compile(text,iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(fixture(iso,Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)).decode())
