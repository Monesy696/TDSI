import datetime as dt,hashlib,json,shutil,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p00'))
import check as prior
GATE=P.parents[2]/'W00'/'gate'
TRAIN=['2026-11-21','2026-11-22','2026-11-24']
TERMINAL=['2026-11-28','2026-11-29','2026-11-30','2026-12-01','2026-12-02','2026-12-03','2026-12-04',
          '2026-11-26','2026-11-27']
ARMS=['profile','ordinary','exact_date','unguarded']
CUTS=[8*3600+10*60,15*3600+35*60,23*3600+55*60,24*3600+18*60]
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return sha(('GT-P01/'+x).encode())[:20]
def best(db,keys,cut,direction):
    db.execute('DELETE FROM local_active')
    db.executemany('INSERT INTO local_active VALUES(?)',((x,) for x in keys))
    a,x,b,r,s=direction
    rows=db.execute('''
      SELECT q.arr,p.dep,p.arr,q.dep,p.id,q.id FROM leg p JOIN leg q ON p.dest=q.origin
      WHERE p.route=? AND q.route=? AND p.origin=? AND p.dest=? AND q.dest=?
       AND p.dep>=? AND q.dep>=p.arr+300 AND p.svc IN local_active AND q.svc IN local_active
      ORDER BY 1,2,3,4,5,6
    ''',(r,s,a,x,b,cut)).fetchall()
    return [len(rows),list(rows[0][:4]) if rows else None]
def run(path,iso):
    all_days=TRAIN+TERMINAL
    prior.DAYS=[d.replace('-','') for d in all_days]
    _,trips,cal,ex,ts,_,excluded=prior.read(path)
    assert excluded==0
    forward={s:digest(s) for r,s in trips.values()}
    inverse={v:s for s,v in forward.items()}
    assert len(inverse)==len(forward)
    db=prior.sql_open(trips,cal,ex,ts)
    db.execute('CREATE TEMP TABLE local_active(svc text primary key)')
    legs=prior.candidates(trips,ts)
    def labels(d):
        return sorted(forward[s] for s in forward if prior.active(s,d.replace('-',''),cal,ex))
    flags={d:any(d.replace('-','')==day for s,day in ex) for d in all_days}
    expected={}
    for d in TERMINAL:
        ds=d.replace('-','')
        expected[d]=[prior.sql_best(db,ds,t,q) for t in CUTS for q in prior.DIRS]
        assert expected[d]==[prior.best(legs,cal,ex,ds,t,q,False) for t in CUTS for q in prior.DIRS]
    out=[]
    for a in ARMS:
        trace=[]; learned=None; used=set()
        def teach(msg):
            nonlocal learned
            assert learned is None
            if msg['op']=='query':
                d=msg['date'];ok=d in TRAIN and d not in used and len(used)<3
                ans={'ok':ok,'tokens':labels(d) if ok else None}
                if ok:used.add(d)
                trace.append([msg,ans,len(used)])
                return ans
            assert msg['op']=='commit'
            learned=msg['stored'];trace.append([msg,None,len(used)])
        iso.child({'phase':'learn','arm':a,'legal':TRAIN,'feed':prior.HASH},teach)
        assert len(used)==3 and learned is not None
        snapshot=iso.HERE/'calendar.json'; payload=enc(learned); assert len(payload)<=16384
        snapshot.write_bytes(payload)
        guards=[]
        def call(feed,days):
            result=None
            def handle(m):
                nonlocal result
                assert result is None and set(m)=={'op','values'} and m['op']=='predict'
                result=m['values']
            req={'phase':'apply','arm':a,'days':[[d,flags[d]] for d in days],'feed':feed}
            iso.child(req,handle,snapshot)
            assert result is not None and [v[0] for v in result]==days
            guards.append([req,result]);return dict(result)
        old=call(prior.HASH,TRAIN); pred=call(prior.HASH,TERMINAL)
        stale=call('0'*64,TRAIN[:1]);assert all(v is None for v in stale.values())
        old_score=[[d,old[d],labels(d)] for d in TRAIN]
        rows=[]
        for d,token in pred.items():
            raw=labels(d); ds=d.replace('-',''); oracle=expected[d]
            estimates=None if token is None else [best(db,[inverse[v] for v in token],t,q)
                                                   for t in CUTS for q in prior.DIRS]
            state='refuse' if estimates is None else 'pass' if token==raw and estimates==oracle else 'wrong'
            rows.append(dict(day=d,tokens=token,terminal_tokens=raw,computed=estimates,expected=oracle,result=state))
        out.append(dict(arm=a,fit_trace=trace,persistence_bytes=len(payload),persistence_sha256=sha(payload),
                        receipt_bytes=sum(len(enc(v))+1 for _,v,_ in trace if v is not None),
                        invocations=guards,old=old_score,assessment=rows))
    return {'feed':prior.HASH,'cutoffs':CUTS,'directions':prior.DIRS,'rows':out}
if __name__=='__main__':
    sys.path.insert(0,str(GATE))
    iso=types.ModuleType('gt_iso');iso.__file__=str(GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td);shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        print(enc(run(Path(sys.argv[1]),iso)).decode())
