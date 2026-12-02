import base64,datetime as dt,json,lzma,shutil,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p01'))
import run as prev
p0=prev.prior
DAYS=[f'2026-12-{d:02}' for d in range(7,13)]
CUTS=[33420,70860,87120]
ARMS=['ref','ordinary','blind','dated']
def original():
    raw=lzma.decompress(base64.b64decode((P.parent/'p01'/'results'/'primary.json.xz.b64').read_bytes()))
    assert prev.sha(raw)=='47054f77f5dda89b58d86379570da77432063349662a44f37288dabe9cdf232e'
    row,=[r for r in json.loads(raw)['rows'] if r['arm']=='profile']
    obj=row['fit_trace'][-1][0]['stored']
    assert prev.sha(prev.enc(obj))==row['persistence_sha256']
    return obj
def cls(d):
    wd=dt.date.fromisoformat(d).weekday()
    return str(0 if wd<5 else wd)
def iso_day(d):return f'{d[:4]}-{d[4:6]}-{d[6:]}'
def run(src,iso,old):
    p0.DAYS=[x.replace('-','') for x in DAYS+prev.TRAIN]
    _,trips,cal,ex,ts,_,excluded=p0.read(src)
    assert excluded==0
    db=p0.sql_open(trips,cal,ex,ts);db.execute('CREATE TEMP TABLE local_active(svc text primary key)')
    ids={s:prev.digest(s) for r,s in trips.values()}
    inverse={v:k for k,v in ids.items()}; assert len(inverse)==len(ids)
    dateblock=[DAYS[0],DAYS[-1]];scope=[p0.HASH,'Red+Orange']
    regular=sorted([ids[s],iso_day(a),iso_day(b),list(mask)] for s,(a,b,mask) in cal.items()
                   if iso_day(a)<=DAYS[-1] and iso_day(b)>=DAYS[0])
    exceptions=sorted([ids[s],iso_day(d),v] for (s,d),v in ex.items() if iso_day(d) in DAYS)
    full=dict(ok=True,scope=scope,range=dateblock,regular=regular,exceptions=exceptions)
    labels=lambda d: sorted(ids[s] for s in ids if p0.active(s,d.replace('-',''),cal,ex))
    old_result=[[d,old['model'][cls(d)],labels(d)] for d in prev.TRAIN]
    assert all(p==q for _,p,q in old_result)
    ss=iso.HERE/'prior.json'; ss.write_bytes(prev.enc(old))
    output=[]
    oracle={d:[p0.sql_best(db,d.replace('-',''),t,k) for t in CUTS for k in p0.DIRS] for d in DAYS}
    for arm in ARMS:
        ledger=0
        for fault,days in [('normal',DAYS),('missing',DAYS[:1]),('wrong',DAYS[-1:])]:
            received=full if fault=='normal' else {'ok':False} if fault=='missing' else {**full,'scope':['0'*64,'Red+Orange']}
            trace=[];commit=None;called=False
            request=dict(arm=arm,range=dateblock,scope=scope,dates=days)
            def handle(msg):
                nonlocal commit,called,ledger
                assert commit is None
                if msg['op']=='read':
                    assert msg=={'op':'read','range':dateblock} and not called and ledger<3
                    called=True;ledger+=1;trace.append([msg,received,ledger])
                    return received
                assert msg['op']=='commit'
                commit=msg;trace.append([msg,None,ledger])
            iso.child(request,handle,ss)
            assert [d for d,c in commit['choices']]==days
            records=[]
            for d,t in commit['choices']:
                count=0
                if t is None:obs=None
                elif t[0]=='literal':obs=t[1]
                else:
                    assert t==['ref',d]
                    obs=old['model'][cls(d)];count=1
                y=None if obs is None else [prev.best(db,[inverse[v] for v in obs],c,k) for c in CUTS for k in p0.DIRS]
                state='refuse' if y is None else 'pass' if obs==labels(d) and y==oracle[d] else 'wrong'
                records.append(dict(day=d,profile=obs,truth=labels(d),pred=y,target=oracle[d],outcome=state,old_call=count))
            output.append(dict(req=request,fault=fault,trace=trace,records=records,
                        bytes=sum(len(prev.enc(a))+len(prev.enc(b))+2 for a,b,_ in trace if b is not None)))
    return dict(old=old,old_checks=old_result,cutoffs=CUTS,rows=output)
if __name__=='__main__':
    sys.path.insert(0,str(prev.GATE));iso=types.ModuleType('gt2_iso');iso.__file__=str(prev.GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        print(prev.enc(run(Path(sys.argv[1]),iso,original())).decode())
