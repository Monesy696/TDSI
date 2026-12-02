import json,sqlite3,sys
from pathlib import Path

d=json.loads(Path(sys.argv[1]).read_text())
def externally(case):
    action,en,a,b,left,right=case
    col={0:'BINARY',1:'NOCASE'}
    with sqlite3.connect(':memory:') as db:
        db.executescript(f'PRAGMA foreign_keys={int(en)}; CREATE TABLE Z(k TEXT COLLATE {col[a]} UNIQUE NOT NULL); CREATE TABLE Y(k TEXT COLLATE {col[b]} UNIQUE NOT NULL, FOREIGN KEY(k) REFERENCES Z(k) ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED); CREATE TABLE X(k TEXT REFERENCES Y(k) ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED);')
        assert db.execute('pragma foreign_keys').fetchone()==(en,)
        db.execute('insert into Z values (?)',(left,))
        db.commit()
        if action=='insert':
            with db:
                db.execute('insert into Y values (?)',(right,))
                stage=db.execute('select count(*) from Y').fetchone()[0]
                err=None
                try:db.commit();ok=True
                except sqlite3.IntegrityError as exc:
                    err=exc.sqlite_errorname;ok=False;db.rollback()
            child=[list(q) for q in db.execute('select * from Y')]
            return dict(value=ok,stage=stage,child=child,error=err,violations=[[{'Y':'c','Z':'p','X':'g'}[q[0]],q[1],{'Y':'c','Z':'p','X':'g'}[q[2]],q[3]] for q in db.execute('pragma foreign_key_check')])
        with db:
            db.execute('insert into Y values (?)',(left,))
            db.execute('insert into X values (?)',(left,))
        with db:db.execute('update Z set k=? where cast(k as blob)=?',(right,left.encode()))
        he=[db.execute('select hex(k) from '+n).fetchone()[0].lower() for n in 'ZYX']
        val=[bytes.fromhex(z).decode() for z in he]
        return dict(value=val,hex=he,violations=[[{'Y':'c','Z':'p','X':'g'}[q[0]],q[1],{'Y':'c','Z':'p','X':'g'}[q[2]],q[3]] for q in db.execute('pragma foreign_key_check')])
def equal(k,a,b):
    if k==0:return a==b
    def lower(x):return x.translate(str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'))
    return lower(a)==lower(b)
def result(rule,s,t,a,b):
    x,y=equal(s,a,b),equal(t,a,b)
    if rule=='P':return x
    if rule=='C':return y
    if rule=='AND':return x and y
    return x or y
def pred(rule,arm,z):
    action,on,p,c,a,b=z
    if not on or not all(isinstance(x,str) and '🙂' not in x for x in (a,b)):return None
    e=result(rule,p,c,a,b)
    if action=='insert':return e
    x=a if e and arm!='bytes' else b
    t=a if result(rule,c,0,a,x) and arm!='bytes' else x
    return [b,x,t]
terms=d['ins']+d['upd']+d['outside']
for z,v in zip(terms,d['terminal']):
    n=externally(z)
    assert {k:x for k,x in v.items() if k!='statements'}==n
    if z[1]:assert not n['violations']
    else:assert n['violations'] and n['value']
truth=[v['value'] for v in d['terminal']]
m=len(d['ins']);j=len(d['upd'])
report={}
def scores(a,b):
    return dict(correct=sum(x==y for x,y in zip(a,b)),wrong=sum(x is not None and x!=y for x,y in zip(a,b)),refused=a.count(None))
for arm,z in d['arms'].items():
    live=['P','C','AND','OR']
    for i,(case,v) in enumerate(z['receipts']):
        assert v['stage']==1
        assert {k:x for k,x in v.items() if k!='statements'}==externally(case)
        live=[h for h in live if pred(h,arm,case)==v['value']]
        assert z['fit']['trace'][i]==[case[2:],v['value'],live]
    if z['receipts']:assert live==z['fit']['roles']
    p=z['pred']; assert p[-3:]==[None,None,None]
    for case,guess in zip(terms,p):
        h=[pred(f,arm,case) for f in z['fit']['roles']]
        assert guess==(h[0] if len(h)>0 and all(h[0]==x for x in h) else None)
    report[arm]=dict(inserts=scores(p[:m],truth[:m]),updates=scores(p[m:m+j],truth[m:m+j]),
        roles=z['fit']['roles'],paid=len(z['receipts']),sql_calls=sum(v['statements'] for c,v in z['receipts']),
        wire=z['wire'],selected=[case[2:] for case,v in z['receipts']])
print(json.dumps(dict(arms=report,sqlite=sqlite3.sqlite_version,held=[m,j],
    terminal_exposed_sql=sum(z['statements'] for z in d['terminal'])),indent=2,sort_keys=True))
