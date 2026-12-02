import datetime as dt,hashlib,json,sys,tarfile,tempfile,types
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(__file__).resolve().parent; ROOT=P.parents[2]; G=ROOT/'W00'/'gate'
sys.path.insert(0,str(ROOT/'cycles/REAL-VERSION-OBSERVABILITY/p00'))
from check import ZIP,FILES,call,zedges,yoff
SLOTS={'left':'Asia/Tehran','right':'America/New_York'}
def stamp(m,d=1):return int(dt.datetime(1978,m,d,tzinfo=dt.timezone.utc).timestamp())
LO,HI=stamp(10),int(dt.datetime(1979,1,1,tzinfo=dt.timezone.utc).timestamp())
ARMS=('fork','central','no_merge','unsafe')
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def bytes_of(x):return len(e(x))+1
def compile_zones(src,work):
    for v in ('2025a','2025b'):
        srcfile=src/(v+'.tgz')
        assert h(srcfile.read_bytes())==ZIP[v]
        d=work/v;d.mkdir()
        with tarfile.open(srcfile) as tar:
            for n in FILES:
                m=tar.getmember(n);assert m.isfile() and m.size<2_000_000
                (d/n).write_bytes(tar.extractfile(m).read())
        call(['zic','-b','fat','-d',str(d/'zones'),*(str(d/n) for n in FILES)])
def packets(work):
    tables={};boundaries=set()
    for v in ('2025a','2025b'):
        for k,n in SLOTS.items():
            path=work/v/'zones'/n
            with path.open('rb') as f:z=ZoneInfo.from_file(f)
            es=[(t,x,y) for t,x,y in zedges(path,1978) if LO<t<HI]
            assert len(es)<=1,(v,k,es)
            start=yoff(z,LO)
            if es:
                t,x,y=es[0];assert start==x and yoff(z,t)==y;boundaries|={t,t-1}
            tables[k,v]=dict(slot=k,scope=[v,n,LO,HI],interval=[LO,HI],start=start,
                             edge=[es[0][0],es[0][2]] if es else None)
    assert tables['left','2025a']['edge']!=tables['left','2025b']['edge']
    return tables,sorted(boundaries|set(range(LO+43200,HI,7*86400)))
def central_fit(p):
    t,b=p['interval'];v=p['start']; xs=[]
    for when,n in ([] if p['edge'] is None else [p['edge']]):
        xs.append([t,when,v]); t,v=when,n
    xs.append([t,b,v])
    return dict(scope=p['scope'],id=h(e(p)),parts=xs,slot=p['slot'])
def arm_run(iso,arm,table,probes):
    fetched={};active={};barred=set();seen=set();rows=[];data_cost=0;coord_cost=0
    schedule=[('fetch','right','2025b'),('replay','right','2025b'),('fetch','left','2025a'),('fetch','left','2025b'),
              ('revoke','left','2025b'),('replay','left','2025b'),('replay','right','2025b')]
    for action,key,version in schedule:
        packet=None;request=None
        if action=='fetch':
            packet=table[key,version]
            if arm=='central':
                request=dict(op='query',slot=key);node=central_fit(packet)
            else:
                rec=[]
                def handle(x):
                    nonlocal request
                    if x['op']=='query':
                        assert request is None and x==dict(op='query',slot=key)
                        request=x;return packet
                    assert request and not rec and x['op']=='commit'
                    rec.append(x['node'])
                iso.child(dict(slot=key),handle)
                assert len(rec)==1;node=rec[0]
            assert request and node['id']==h(e(packet)) and node['slot']==key
            data_cost+=bytes_of(request)+bytes_of(packet)
            assert len(fetched)<3 and data_cost<=768
            fetched[key,version]=node
        else:
            node=fetched[key,version]
        envelop=dict(op='revoke',id=node['id']) if action=='revoke' else dict(op='deliver',node=node)
        coord_cost+=0 if arm=='central' else bytes_of(envelop)
        assert coord_cost<=2048
        ident=node['id'];state='unknown'
        if action=='revoke':
            if arm=='unsafe':state='ignored-revocation'
            else:
                barred.add(ident)
                if key in active and active[key]['id']==ident:del active[key]
                state='revoked'
        elif arm=='unsafe':
            active[key]=node;state='accepted-unchecked'
        elif ident in barred:state='blocked-revoked'
        elif node['scope']!=['2025b',SLOTS[key],LO,HI]:state='blocked-scope'
        elif ident in seen:state='deduplicated'
        else:
            seen.add(ident);active[key]=node;state='accepted'
        def solve(n,t):
            if n is None:return None
            return next((x for a,b,x in n['parts'] if a<=t<b),None)
        right=[solve(active.get('right'),t) for t in probes]
        left=[solve(active.get('left'),t) for t in probes]
        pair=[a-b if a is not None and b is not None and arm!='no_merge' else None for a,b in zip(left,right)]
        rows.append(dict(event=[action,key,version],request=request,packet=packet,envelope=envelop,status=state,
                         active={k:v['id'] for k,v in active.items()},retained_bytes=len(e({'active':active,'seen':sorted(seen),'barred':sorted(barred)})),
                         right=right,pair=pair,source_total=data_cost,message_total=coord_cost))
    return rows
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('w10isolated');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);iso.HERE=d;(d/'learner.py').write_bytes((P/'child.py').read_bytes())
        zones=d/'compiled';zones.mkdir();compile_zones(Path(sys.argv[1]),zones)
        table,probes=packets(zones)
        if len(sys.argv)>2:
            to=Path(sys.argv[2]);to.mkdir()
            for v in ('2025a','2025b'):
                for slot,name in SLOTS.items():(to/(v+'-'+slot)).write_bytes((zones/v/'zones'/name).read_bytes())
        result=dict(probes=probes,arms={a:arm_run(iso,a,table,probes) for a in ARMS},
                    versions={v:ZIP[v] for v in ('2025a','2025b')})
        print(e(result).decode())
