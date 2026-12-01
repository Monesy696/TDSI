import base64,hashlib,json,sqlite3,sys,tempfile
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
def examine(path):
    with sqlite3.connect(path) as c:
        c.execute('pragma foreign_keys=on')
        return dict(ddl=dict(c.execute("select name,sql from sqlite_schema where sql is not null and type='table'")),
        rows={k:[list(z) for z in c.execute('select x from '+k)] for k in 'pcg'},
        edges={k:[list(z) for z in c.execute('pragma foreign_key_list('+k+')')] for k in 'cg'},
        verified=bool(c.execute('pragma foreign_keys').fetchone()[0] and not c.execute('pragma foreign_key_check').fetchall()))
def inspect(path,k,pair):
    x,y=pair
    with sqlite3.connect(':memory:') as c:
        with sqlite3.connect(path) as src:src.backup(c)
        c.execute('pragma foreign_keys=on'); assert c.execute('pragma foreign_keys').fetchone()==(1,)
        c.execute('insert into p values (?)',(x,))
        if k==0:
            c.execute('insert into c values (?)',(y,))
            try:c.commit();s=True
            except sqlite3.IntegrityError:c.rollback();s=False
            assert not c.execute('pragma foreign_key_check').fetchall()
            return s
        for t in 'cg':c.execute('insert into '+t+' values (?)',(x,))
        c.execute('update p set x=? where hex(x)=?',(y,x.encode().hex().upper()))
        c.commit()
        scopes=['p','c'] if k==1 else ['p','c','g']
        assert not c.execute('pragma foreign_key_check').fetchall()
        return [c.execute('select x from '+t+' where rowid=2').fetchone()[0] for t in scopes]
def aggregate(a,b):
    return dict(correct=sum(x==y for x,y in zip(a,b)),wrong=sum(x is not None and x!=y for x,y in zip(a,b)),refused=a.count(None))
with tempfile.TemporaryDirectory() as temp:
    paths=[]
    for i,b in enumerate(d['images']):
        path=Path(temp)/(str(i)+'.db');raw=base64.b64decode(b);path.write_bytes(raw);paths.append(path)
        assert hashlib.sha256(raw).hexdigest()==d['image_hashes'][i]
        assert examine(path)=={k:v for k,v in d['manifests'][i].items() if k!='statements'}
    o,n=paths; assert d['restore']==d['image_hashes'][0]
    assert d['auth']==dict(good=True,missing=False,bad_edge=False,off=False)
    assert not d['off']['verified']
    contrast=[]
    for i,x in enumerate(d['dev']):
        old,new=inspect(o,i,x),inspect(n,i,x)
        assert old==d['oldqual'][i]['value']
        if old!=new:contrast.append(i)
    assert contrast==d['impact']
    extern={}
    for e,path in zip(('old','new'),paths):
        z=[]
        for i,group in enumerate(d['terms']):
            out=[inspect(path,i,p) for p in group]
            assert out==[r['value'] for r in d['truth'][e][i]]
            z+=out
        extern[e]=z
    report={}
    real=d['truth']['new']
    for k,a in d['arms'].items():
        assert a['refused_unscoped']
        assert a['mask']==[i for i,r in a['receipts']]
        for i,r in a['receipts']:assert r['value']==inspect(n,i,d['dev'][i])
        report[k]=dict(**aggregate(sum(a['pred'],[]),extern['new']),mask=a['mask'],
            native=len(a['receipts']),sql=sum(r['statements'] for i,r in a['receipts']))
    print(json.dumps(dict(arms=report,independent_sqlite=sqlite3.sqlite_version,impact=contrast,
        common_sql=sum(z['statements'] for z in d['manifests'])+sum(z['statements'] for z in d['oldqual']),
        terminal_sql=sum(r['statements'] for e in d['truth'].values() for t in e for r in t),
        migration_correctly_detected_delta=sum(o!=n for o,n in zip(extern['old'],extern['new'])),
        image_bytes=[len(base64.b64decode(b)) for b in d['images']]),indent=2,sort_keys=True))
