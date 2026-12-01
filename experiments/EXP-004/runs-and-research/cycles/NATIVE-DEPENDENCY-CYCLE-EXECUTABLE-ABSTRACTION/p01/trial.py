import base64,hashlib,json,lzma,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
PRIOR='8b90ca95227034fab7d44563595c06e3beeceb51a3cbdce21dab53c3c7667790'
FIX={
 'dag':('abc',[('a','b',0),('b','c',0)]),
 'mixed':('abc',[('a','b',0),('b','c',0),('c','a',1)]),
 'impossible':('abc',[('a','b',0),('b','c',0),('c','a',0)]),
 'pair':('abc',[('a','b',1),('b','a',1)]),
 'bridge':('abcde',[('a','b',1),('b','a',0),('c','d',0),('d','c',1),('e','a',0),('e','c',0)]),
}
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def section(k,d):
    return 'f'+k+' INT REFERENCES '+k+'(id)'+(' DEFERRABLE INITIALLY DEFERRED' if d else '')
def trial(ns,edges,order,key):
    db=sqlite3.connect(':memory:',isolation_level=None);db.execute('PRAGMA foreign_keys=ON')
    for i in ns:
        columns=['id INTEGER PRIMARY KEY']+[section(j,d) for a,j,d in edges if a==i]
        db.execute('CREATE TABLE '+i+'('+','.join(columns)+')')
    db.execute('BEGIN')
    trace=[];stage='statement'
    try:
        for i in order:
            vals=[key]+[key for a,j,f in edges if a==i]
            assert i in ns
            db.execute('INSERT INTO '+i+' VALUES('+','.join('?' for _ in vals)+')',vals);trace.append(i)
        stage='commit';db.execute('COMMIT');stage='ok'
    except sqlite3.IntegrityError:db.execute('ROLLBACK')
    ids=[db.execute('SELECT id FROM '+i).fetchall() for i in ns]
    y=dict(stage=stage,applied_before_end=trace,rows=ids,integrity=db.execute('PRAGMA foreign_key_check').fetchall())
    db.close();return y
def main(iso):
    p=R/'cycles/CONTEXT-INDEXED-PROOF-REINVESTMENT/p01/results/primary.json.xz.b64'
    raw=lzma.decompress(base64.b64decode(p.read_bytes()));assert hashlib.sha256(raw).hexdigest()==PRIOR
    assert json.loads(raw)['arms']['typed']['state']['base']=='statement'
    assert trial('ab',[('a','b',0)],['a'],773)['stage']=='statement'
    o={}
    for name,(ns,es) in FIX.items():
        arm={}
        for a in ('typed','ordinary','flat','missing','stale'):
            ledger=[];row=[]
            def call(m):
                if m['op']=='program':row.append(m);return
                k=m['i'];assert m['op']=='edge' and k==len(ledger) and not row
                (left,right,d)=es[k]
                z=trial(left+right,[(left,right,d)],[left],29)
                assert z['stage'] in ('statement','commit') and not any(z['rows'])
                reply=dict(scope='obsolete' if a=='stale' and k==len(es)-1 else name,event=z['stage'])
                byte=len(e(m))+len(e(reply))+2
                ledger.append(dict(req=m,reply=reply,bytes=byte))
                assert len(ledger)<=8 and sum(r['bytes'] for r in ledger)<=1024
                return reply
            iso.child(dict(nodes=list(ns),edges=[(a,b) for a,b,d in es],scope=name,arm=a),call)
            assert len(row)==1
            model=row[0];snap=iso.HERE/'model.json';snap.write_bytes(e(model));reopen=[]
            iso.child(dict(phase='reopen'),lambda m:reopen.append(m),snap)
            assert len(reopen)==1 and reopen[0]==dict(op='order',order=model['order'])
            p=reopen[0]['order'];r=[trial(ns,es,p,i) if p else None for i in (111,203)]
            arm[a]=dict(program=model,trace=ledger,terminal=r,stored=len(e(model)))
        o[name]=dict(nodes=ns,edges=es,arms=arm)
    return dict(sqlite=sqlite3.sqlite_version,results=o,source=PRIOR,terminal_keys=[111,203])
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('sccgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(main(iso)).decode())
