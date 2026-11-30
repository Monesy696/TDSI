import base64,hashlib,json,lzma,shutil,sys,tempfile,types
from pathlib import Path
from source import DAYS,CUTS,DIR,records
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p01'))
import run as prev
p0=prev.prior
ARMS=['ref','ordinary','save','cold']
FAULTS=['normal','no_topology','stale_topology','no_blue','no_parent']
def archive(sub,digest):
    raw=lzma.decompress(base64.b64decode((P.parent/sub/'results'/'primary.json.xz.b64').read_bytes()))
    assert prev.sha(raw)==digest
    return json.loads(raw)
def retained():
    x=archive('p02','c0ba6e2db2d712c63b12b2b78d4315bc76f3eef6fb4b4d623fdcfd83791a005d')
    r,=[r for r in x['rows'] if r['req']['arm']=='ref' and r['fault']=='normal']
    old=x['old']
    assert old['feed']==p0.HASH
    # Decode learner-committed references, never terminal answer fields.
    refs=dict(r['trace'][-1][0]['choices'])
    assert all(refs[d]==['ref',d] for d in DAYS)
    return {d:old['model']['0'] for d in DAYS},old
def sql_terminal(db,d,t,side):
    r,a,x=DIR[2*side];s,xx,b=DIR[2*side+1]; assert x==xx
    return p0.sql_best(db,d.replace('-',''),t,(a,x,b,r,s))
def run(src,iso):
    old,oldmodel=retained()
    p0.DAYS=[d.replace('-','') for d in DAYS+prev.TRAIN]
    _,oldtrips,oc,oe,op,_,excluded=p0.read(src);assert excluded==0
    odb=p0.sql_open(oldtrips,oc,oe,op)
    odb.execute('CREATE TEMP TABLE local_active(svc text primary key)')
    keymap={prev.digest(s):s for _,s in oldtrips.values()}
    old_checks=[]
    for d in DAYS:
        s=d.replace('-','')
        q=sorted(k for k,v in keymap.items() if p0.active(v,s,oc,oe))
        assert old[d]==q
        got=[prev.best(odb,[keymap[k] for k in old[d]],t,dr) for t in CUTS for dr in p0.DIRS]
        assert got==[p0.sql_best(odb,s,t,dr) for t in CUTS for dr in p0.DIRS]
        old_checks.append([d,len(got)])
    trips,cal,ex,points,top=records(src,p0,prev.digest)
    by={r:{s for rr,s in trips.values() if r==rr} for r in ('Blue','Orange')}
    date_sets={r:{d:sorted(prev.digest(s) for s in ss if p0.active(s,d.replace('-',''),cal,ex)) for d in DAYS} for r,ss in by.items()}
    scope=[p0.HASH,'Blue+Orange:State',DAYS]
    old_orange={d:[v for v in old[d] if keymap[v] in by['Orange']] for d in DAYS}
    assert old_orange==date_sets['Orange']
    db=p0.sql_open(trips,cal,ex,points)
    truth=[sql_terminal(db,d,t,i) for d in DAYS for t in CUTS for i in (0,1)]
    values={'orange':date_sets['Orange'],'blue':date_sets['Blue'],'topology':top}
    out=[]
    for arm in ARMS:
        paid=0
        for fault in FAULTS:
            s={'scope':scope,'orange':old_orange if arm!='cold' and fault!='no_parent' else None}
            snap=iso.HERE/'prior.json'; sbytes=prev.enc(s);snap.write_bytes(sbytes)
            req=dict(arm=arm,scope=scope,days=DAYS,cutoffs=CUTS)
            trace=[];commit=None;bought=set()
            def handle(m):
                nonlocal commit,paid
                assert commit is None
                if m['op']=='read':
                    k=m['key'];assert k in values and k not in bought and len(bought)<2 and paid<10
                    bought.add(k);paid+=1
                    if (fault,k) in [('no_topology','topology'),('no_blue','blue')]:
                        reply={'ok':False}
                    else:
                        authority=scope if (fault,k)!=('stale_topology','topology') else ['0'*64,*scope[1:]]
                        reply=dict(ok=True,key=k,scope=authority,values=values[k])
                    raw=prev.enc(reply)
                    trace.append(dict(message=m,receipt_sha256=prev.sha(raw),wire=len(prev.enc(m))+len(raw)+2,
                                      ok=reply['ok'],scope_match=reply.get('scope')==scope,paid=paid))
                    return reply
                assert m['op']=='commit'
                commit=m
            iso.child(req,handle,snap)
            p=commit['results']
            verdict='refuse' if p is None else 'pass' if p==truth else 'wrong'
            out.append(dict(request=req,scenario=fault,snapshot_bytes=len(sbytes),trace=trace,
                            commit=commit,verdict=verdict))
    return dict(old_checks=old_checks,truth=truth,rows=out,topology_rows={k:len(v) for k,v in top.items()},
                old_acquired_model_sha256=prev.sha(prev.enc(oldmodel)))
if __name__=='__main__':
    sys.path.insert(0,str(prev.GATE));iso=types.ModuleType('gt3_iso');iso.__file__=str(prev.GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        print(prev.enc(run(Path(sys.argv[1]),iso)).decode())
