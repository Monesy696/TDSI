import base64,hashlib,importlib.util,json,shutil,sqlite3,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2]
def helper(name,file):
    s=importlib.util.spec_from_file_location(name,file); m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
fk=helper('fk',R/'cycles/NATIVE-COLLATION-CONSTRAINT-ROLE-COMPOSITION/p01/trial.py')
def jd(o):return json.dumps(o,sort_keys=True,separators=(',',':'))
def hashb(b):return hashlib.sha256(b).hexdigest()
def create(n,coll,r=None):
    extra='' if r is None else f' REFERENCES {r}(x) ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED'
    return f'CREATE TABLE {n}(x TEXT COLLATE {coll} PRIMARY KEY{extra})'
class DB:
    def __init__(self,path):
        self.conn=sqlite3.connect(path,isolation_level=None);self.n=0
    def q(self,s,b=()):
        self.n+=1;return self.conn.execute(s,b)
    def close(self):self.conn.close()
def shape(d):
    return dict(ddl=dict(d.q("SELECT name,sql FROM sqlite_schema WHERE type='table' ORDER BY name")),
       rows={t:d.q(f'SELECT x FROM {t} ORDER BY hex(x)').fetchall() for t in 'pcg'},
       edges={t:d.q(f'PRAGMA foreign_key_list({t})').fetchall() for t in 'cg'},
       verified=d.q('pragma foreign_keys').fetchone()[0]==1 and not d.q('pragma foreign_key_check').fetchall())
def ready(path,version,change):
    d=DB(path)
    if not change:
        d.q('PRAGMA foreign_keys=ON')
        d.q(create('p','BINARY'));d.q(create('c','NOCASE','p'));d.q(create('g','BINARY','c'))
        for t in 'pcg':d.q(f'INSERT INTO {t} VALUES (?)',('seed Ω',))
    else:
        d.q('PRAGMA foreign_keys=OFF');d.q('BEGIN IMMEDIATE')
        d.q(create('c_new','BINARY','p'))
        d.q('INSERT INTO c_new SELECT x FROM c');d.q('DROP TABLE c');d.q('ALTER TABLE c_new RENAME TO c')
        assert not d.q('PRAGMA foreign_key_check').fetchall()
        d.q('COMMIT');d.q('PRAGMA foreign_keys=ON')
    d.q(f'PRAGMA user_version={version}')
    m=shape(d);m['statements']=d.n;d.close()
    return m
E=('admit','edge','case','distinct','noop')
D=[('h','H'),('iÉ','IÉ'),('jΩ','JΩ'),('kÉ','xÉ'),('n','n')]
T=[[('q','Q'),('rβ','Rβ')],[('sÉ','SÉ'),('aΩ','AΩ')],[('eΩ','EΩ'),('fÉ','FÉ')],[('g','t'),('öa','öb')],[('lΩ','lΩ'),('z','z')]]
def actual(path,temp,i,pair):
    shutil.copyfile(path,temp)
    d=DB(temp);d.q('PRAGMA foreign_keys=ON')
    x,y=pair;d.q('BEGIN')
    d.q('INSERT INTO p VALUES (?)',(x,))
    if i==0:
        d.q('INSERT INTO c VALUES (?)',(y,))
        try:d.q('COMMIT');v=True
        except sqlite3.IntegrityError:d.q('ROLLBACK');v=False
    else:
        for t in 'cg':d.q(f'INSERT INTO {t} VALUES (?)',(x,))
        d.q('UPDATE p SET x=? WHERE CAST(x AS BLOB)=?',(y,x.encode()));d.q('COMMIT')
        row=list(d.q('SELECT p.x,c.x,g.x FROM p,c,g WHERE p.x<>? AND c.x<>? AND g.x<>?',('seed Ω',)*3).fetchone())
        v=row[:2] if i==1 else row
    check=d.q('PRAGMA foreign_key_check').fetchall()
    assert not check
    n=d.n;d.close()
    return dict(value=v,statements=n)
def core():
    g=fk.donors()
    raw=fk.load('cycles/NATIVE-COLLATION-CONSTRAINT-ROLE-COMPOSITION/p01/results/primary.json.xz.b64','6fa750b5d44a76b4d92b4ed5b91657bf8737a0352822bc21b9950312a3bf935f')
    assert raw['arms']['indexed']['fit']['roles']==['P']
    def eq(i,a,b):
        v=set()
        for cut,l,r in g['eq'][str(i)]:
            def key(s):return ''.join(g['tables'][l if len(x.encode())<=cut else r][x] for x in s)
            v.add(key(a)==key(b))
        assert len(v)==1
        return v.pop()
    def predict(i,slot,pair):
        a,b=pair
        if i==0:return eq(0,a,b)
        child=a if eq(0,a,b) else b
        return [b,child] if i==1 else [b,child,a if eq(slot,a,child) else child]
    return eq,predict
def grant(old,new):
    return bool(old and new and old['verified'] and new['verified']
       and old['rows']==new['rows'] and old['edges']==new['edges']
       and all(old['ddl'][k]==new['ddl'][k] for k in ('p','g'))
       and 'COLLATE NOCASE' in old['ddl']['c'] and 'COLLATE BINARY' in new['ddl']['c'])
def main(path):
    root=Path(path);old=root/'old.db';new=root/'new.db';temp=root/'probe.db'
    m=ready(old,1,False);before=old.read_bytes();shutil.copyfile(old,new);n=ready(new,2,True)
    after=new.read_bytes()
    assert m['verified'] and n['verified'] and m['rows']==n['rows'] and m['edges']==n['edges']
    assert [k for k in m['ddl'] if m['ddl'][k]!=n['ddl'][k]]==['c']
    assert 'COLLATE NOCASE' in m['ddl']['c'] and 'COLLATE BINARY' in n['ddl']['c']
    eq,pred=core()
    bad=dict(n,edges=dict(n['edges'],g=[]))
    off_db=DB(new);off_db.q('PRAGMA foreign_keys=OFF');off=shape(off_db);off_db.close()
    auth=dict(good=grant(m,n),missing=grant(m,None),bad_edge=grant(m,bad),off=grant(m,off))
    assert auth==dict(good=True,missing=False,bad_edge=False,off=False)
    for i,pairs in enumerate([[v] for v in D]):
        for a,b in pairs:
            wanted=(False,True) if i<3 else (False,False) if i==3 else (True,True)
            assert (eq(0,a,b),eq(1,a,b))==wanted
    oldqual=[actual(old,temp,i,pair) for i,pair in enumerate(D)]
    assert all(v['value']==pred(i,1,pair) for i,(v,pair) in enumerate(zip(oldqual,D)))
    impact=[i for i,pair in enumerate(D) if pred(i,0,pair)!=pred(i,1,pair)]
    # Conservative structural path intersects changed C for full-chain projections.
    coarse=[i for i,refs in enumerate([{'p'},{'p'},{'p','c'},{'p','c'},{'p','c'}]) if refs & {'c'}]
    masks={'full':list(range(5)),'ordinary-coarse':coarse,'selective':impact,
           'ordinary-exact':[i for i in coarse if pred(i,0,D[i])!=pred(i,1,D[i])],
           'local-only':[],'no-proof':[]}
    arms={}
    for name,mask in masks.items():
        receipts=[[i,actual(new,temp,i,D[i])] for i in mask]
        assert all(v['value']==pred(i,0,D[i]) for i,v in receipts)
        use=1 if name=='local-only' else 0
        arms[name]=dict(mask=mask,receipts=receipts,
            pred=[[pred(i,use,x) if grant(m,None if name=='no-proof' else n) else None for x in group] for i,group in enumerate(T)],
            refused_unscoped=not grant(m,off))
    truth={e:[[actual(p,temp,i,x) for x in group] for i,group in enumerate(T)] for e,p in [('old',old),('new',new)]}
    assert old.read_bytes()==before and new.read_bytes()==after
    restore=root/'restore.db';shutil.copyfile(old,restore)
    check=DB(restore);check.q('pragma foreign_keys=on');restored=shape(check);check.close()
    assert restored['verified'] and restored['rows']==m['rows'] and restore.read_bytes()==before
    return dict(sqlite=sqlite3.sqlite_version,manifests=[m,n],images=[base64.b64encode(x).decode() for x in (before,after)],
        image_hashes=[hashb(x) for x in (before,after)],restore=hashb(restore.read_bytes()),arms=arms,truth=truth,dev=D,terms=T,contracts=E,
        oldqual=oldqual,impact=impact,auth=auth,off=off)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:print(jd(main(tmp)))
