import base64,hashlib,json,lzma,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
def load(p,h):
    b=lzma.decompress(base64.b64decode((R/p).read_bytes()))
    assert hashlib.sha256(b).hexdigest()==h
    return json.loads(b)
def donors():
    u=load('cycles/COMPOSED-QUESTIONS-UNICODE-ORDER/p01/results/primary.json.xz.b64','5c11d29195c0bc11cb9a700bf8e3e95f7a242b74ec59ec7c26a59448d8d28ce3')
    o=load('cycles/INDUCED-CROSS-LAYER-WITNESS-FAMILY/p01/results/primary.json.xz.b64','b057501a0bcc395142ec21dce250eee7cea174987d2f6c024079ef7797a7c67f')
    t=[{c:c for c in u['alphabet']}]+[u['teach']['out']['tables'][k] for k in sorted(u['admitted'])]
    return dict(tables=t,eq={str(i):o['runs']['indexed']['w'+str(i)]['state']['rules'] for i in (0,1)})
COL=('BINARY','NOCASE')
def native(case):
    op,en,p,c,x,y=case; db=sqlite3.connect(':memory:',isolation_level=None);n=0
    def q(sql,params=()):
        nonlocal n;n+=1;return db.execute(sql,params)
    q('PRAGMA foreign_keys='+('ON' if en else 'OFF'))
    assert q('PRAGMA foreign_keys').fetchone()==(en,)
    q(f'CREATE TABLE p(x TEXT COLLATE {COL[p]} PRIMARY KEY)')
    q(f'CREATE TABLE c(x TEXT COLLATE {COL[c]} PRIMARY KEY REFERENCES p(x) ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED)')
    q('INSERT INTO p VALUES (?)',(x,))
    if op=='insert':
        q('BEGIN');q('INSERT INTO c VALUES (?)',(y,));stage=q('SELECT count(*) FROM c').fetchone()[0]
        error=None
        try:q('COMMIT');ok=True
        except sqlite3.IntegrityError as ex:
            error=ex.sqlite_errorname;ok=False;q('ROLLBACK')
        child=q('SELECT x FROM c').fetchall()
        out=q('PRAGMA foreign_key_check').fetchall()
        return dict(value=ok,stage=stage,child=child,violations=out,error=error,statements=n)
    q('CREATE TABLE g(x TEXT COLLATE BINARY REFERENCES c(x) ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED)')
    q('INSERT INTO c VALUES (?)',(x,));q('INSERT INTO g VALUES (?)',(x,))
    q('BEGIN');q('UPDATE p SET x=?',(y,));q('COMMIT')
    v=q('SELECT p.x,c.x,g.x FROM p,c,g').fetchone()
    out=q('PRAGMA foreign_key_check').fetchall()
    return dict(value=v,violations=out,hex=[s.encode().hex() for s in v],statements=n)
def main(iso):
    g=donors();dev=list('ACFHTacfht')
    ins=[['insert',True,p,c,x,y] for p,c in ((0,1),(1,0)) for x,y in [('g','G'),('mÉ','MÉ'),('zΩ','Zω'),('q','q'),('m','z'),('É','é')]]
    upd=[['update',True,p,c,x,y] for p,c in ((0,1),(1,0),(0,0),(1,1)) for x,y in [('gÉ','GÉ'),('mΩ','zΩ'),('q','q')]]
    outside=[['insert',False,0,1,'g','G']]
    guards=[['insert',True,0,1,'🙂','G'],['update',True,1,0,None,'G']]
    terms=ins+upd+outside+guards
    arms={};dest=iso.HERE/'snapshot.json'
    for pol in ('indexed','ordinary','fixed','noproof','child','bytes','source'):
        receipts=[];o=[];wire=[]
        if pol in ('source','child','noproof'):
            o.append(dict(roles=['P'] if pol=='source' else ['C'] if pol=='child' else ['P','C','AND','OR'],trace=[]))
        else:
            x=dict(**g,phase='fit',policy='indexed' if pol=='bytes' else pol,dev=dev);wire.append(x)
            def cb(r):
                wire.append(r)
                if r['op']=='buy':
                    p,c,a,b=r['case'];assert len(receipts)<2 and a in dev and b in dev and a!=b and p in (0,1) and c in (0,1)
                    case=['insert',True,p,c,a,b]
                    result=native(case);receipts.append([case,result])
                    reply={'committed':result['value']};wire.append(reply);return reply
                assert r['op']=='state' and not o;o.append(r)
            iso.child(x,cb)
        assert len(o)==1 and len(receipts)<=2
        dest.write_bytes(iso.encoded(o[0]))
        x=dict(**g,phase='eval',policy=pol,cases=terms);z=[]
        iso.child(x,lambda r:z.append(r),dest)
        assert len(z)==1
        wire.extend([x,z[0]])
        arms[pol]=dict(receipts=receipts,fit=o[0],pred=z[0]['values'],wire=sum(len(iso.encoded(x))+1 for x in wire))
    other=native(outside[0])
    return dict(sqlite=sqlite3.sqlite_version,arms=arms,ins=ins,upd=upd,outside=outside,guards=guards,
        terminal=[native(c) for c in ins+upd]+[other])
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('gate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(iso.encoded(main(iso)).decode())
