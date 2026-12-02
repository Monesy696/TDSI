import json,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
F={'bag':'SUM(x)','set':'SUM(DISTINCT x)','hybrid':'SUM(x)+CASE WHEN COUNT(*)>=4 THEN 1 ELSE 0 END'}
ARMS=('spread','ordinary','fixed','unsafe')
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def cases():
    for i in range(48):
        a=[20+i%7,27+i%7];b=[30+i%7]
        if i%3:b.extend([36+i%7]*(2 if i%3==1 else 1))
        k=[44+i%4,45+i%3] if i%2==0 else [a[0],b[0]]
        yield a,b,k
def run(iso,db):
    task=[(a,b,not set(k).intersection(a+b)) for a,b,k in cases()]
    arms={}
    for engine,sql in F.items():
        rows={}
        for arm in ARMS:
            ledger=[];commit=[]
            def teach(msg):
                if msg['op']=='commit':
                    assert not commit and len(ledger)==2
                    commit.append(msg);return
                assert not commit and msg['op']=='query' and not set(msg['x'])-{1,2,3}
                assert (len(ledger)==0 and msg['x']==[2]) or (len(ledger)==1 and len(msg['x']) in (2,3) and msg['x']==sorted(msg['x']))
                db.execute('DELETE FROM demo')
                db.executemany('INSERT INTO demo VALUES (?)',[(n,) for n in msg['x']])
                val,=db.execute('SELECT '+sql+' FROM demo').fetchone()
                rep=dict(value=val);cost=len(e(msg))+len(e(rep))+2
                ledger.append(dict(request=msg,reply=rep,bytes=cost,total=cost+sum(x['bytes'] for x in ledger)))
                assert ledger[-1]['total']<=256
                return rep
            iso.child(dict(phase='teach',arm=arm),teach);assert len(commit)==1
            snap=iso.HERE/'program.json';snap.write_bytes(e(commit[0]['program']));res=[]
            iso.child(dict(phase='test',task=task),lambda m:res.append(m),snap)
            assert len(res)==1 and len(res[0]['out'])==48 and res[0]['op']=='predictions'
            rows[arm]=dict(ledger=ledger,commit=commit[0],prediction=res[0],persistent_bytes=snap.stat().st_size)
        arms[engine]=rows
    return dict(arms=arms,probe_count=48,terminal_input_bytes=len(e(task)),sqlite=sqlite3.sqlite_version)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('relgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        db=sqlite3.connect(':memory:');db.execute('CREATE TABLE demo(x INTEGER)')
        print(e(run(iso,db)).decode())
