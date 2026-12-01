import json,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
K=('base','late','deferred','reset');S=['base','late','base','deferred','reset']
ARMS=('typed','ordinary','check_all','no_reinvest','stale','flat')
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def connection(k):
    db=sqlite3.connect(':memory:',isolation_level=None)
    db.execute('PRAGMA foreign_keys=OFF' if k=='late' else 'PRAGMA foreign_keys=ON')
    db.executescript('CREATE TABLE p(id INTEGER PRIMARY KEY);CREATE TABLE c(id INTEGER REFERENCES p(id));INSERT INTO p VALUES(1);')
    db.execute('BEGIN')
    if k=='late':db.execute('PRAGMA foreign_keys=ON')
    if k in ('deferred','reset'):db.execute('PRAGMA defer_foreign_keys=ON')
    if k=='reset':
        db.execute('COMMIT');db.execute('BEGIN')
    return db
def event(k,v):
    db=connection(k);marks=[db.execute('PRAGMA '+i).fetchone()[0] for i in ('foreign_keys','defer_foreign_keys')]
    status='statement'
    try:
        db.execute('INSERT INTO c VALUES(?)',(v,))
        status='commit';db.execute('COMMIT'); status='ok'
    except sqlite3.IntegrityError:pass
    db.close();return status,marks
def run(iso):
    finalized={};p=iso.HERE/'state';ids=(1,1,1,11,12,13)
    for a in ARMS:
        ledger=[]
        def fit(phase,cap,state=None):
            out=[]
            def handler(m):
                if m['op']=='commit':out.append(m);return
                k=m['context'];assert k in K and not out and len(ledger)<4
                obs,marks=event(k,123)
                reply=dict(context=k,epoch='old' if a=='stale' and k=='deferred' else 'v1',event=obs)
                n=len(e(m))+len(e(reply))+2;ledger.append(dict(phase=phase,req=m,reply=reply,bytes=n,native_flags=marks))
                assert sum(z['bytes'] for z in ledger)<=1024
                return reply
            if state is not None:p.write_bytes(e(state))
            iso.child(dict(phase=phase,arm=a,cap=cap,schedule=S,epoch='v1'),handler,p if state is not None else None)
            assert len(out)==1 and out[0]['op']=='commit';return out[0]['state']
        def use(state,tasks):
            r=[];p.write_bytes(e(state));iso.child(dict(phase='test',arm=a,queries=[[k,v==1] for k,v in tasks]),lambda m:r.append(m),p)
            assert len(r)==1 and len(r[0]['out'])==len(tasks);return r[0]['out']
        old=fit('learn',1)
        pre=[('base',v) for v in ids]
        first=use(old,pre)
        assert [r[0] for r in first]==[event(k,v)[0] for k,v in pre]
        new=fit('extend',3,old)
        tasks=[(k,v) for k in K for v in ids]
        rows=use(new,tasks)
        finalized[a]=dict(first=first,final=rows,state=new,ledger=ledger,prequalified=True,bytes=len(e(new)))
    return dict(arms=finalized,engine=sqlite3.sqlite_version,tasks=[[k,v] for k in K for v in ids])
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('txgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(run(iso)).decode())
