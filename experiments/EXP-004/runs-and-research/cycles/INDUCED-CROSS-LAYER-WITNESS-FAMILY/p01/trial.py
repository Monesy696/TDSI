import base64,hashlib,json,lzma,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
SHA='5c11d29195c0bc11cb9a700bf8e3e95f7a242b74ec59ec7c26a59448d8d28ce3'
def tables():
    p=R/'cycles/COMPOSED-QUESTIONS-UNICODE-ORDER/p01/results/primary.json.xz.b64'
    b=lzma.decompress(base64.b64decode(p.read_bytes()));assert hashlib.sha256(b).hexdigest()==SHA
    u=json.loads(b);return {k:u['teach']['out']['tables'][k] for k in u['admitted']}
def cases():
    # Sealed content (not received by fit or used to construct targets) plus fresh text frames.
    stem=[('G','g'),('M','m'),('L','l'),('Z','z'),('É','é'),('Î','î'),('Ω','ω'),('Σ','ς'),('K','K'),('ß','SS'),
          ('Ａ','A'),('ﬃ','ffi'),('gÉ','GÉ'),('mΩ','Mω'),('g','m'),('m','m '),('ΣG','Σg'),('Ω','Ω')]
    fill=[['r|'+a+'|p','r|'+b+'|p'] for a,b in stem]
    # trailing space must remain terminal for real RTRIM positive cases
    fill.extend([['mZ','mZ '],['ÉΩ','ÉΩ '],['gm','Gm'],['mΩG','MΩg'],['mΩG','Mωg'],['x|m','x|m']])
    sealed=set(''.join(a+b for a,b in stem))|set('mZÉΩgG')
    sealed.discard(' ');return fill,sorted(sealed)
EXTRA=[['🙂','m'],['m'*13,'m'],[None,'m']]
WORLDS={'w0':'BINARY','w1':'NOCASE','w2':'RTRIM'}
def actual(db,mode,pair):
    assert mode in WORLDS.values()
    return db.execute(f'WITH l(x) AS (VALUES (?)),r(x) AS (VALUES (?)) SELECT count(*) FROM l JOIN r ON l.x COLLATE {mode} = r.x',pair).fetchone()[0]
def main(iso):
    t=tables();term,sealed=cases();snap=iso.HERE/'snapshot.json'
    training=sqlite3.connect(':memory:');runs={}
    for policy in ('indexed','ordinary','global','fixed','safe','blind','source'):
        states={};arms={}
        for e,provider in WORLDS.items():
            ev=[];st=[];traffic=[]
            if policy in ('safe','blind') and e!='w0':st.append(states['w0'])
            elif policy=='source':st.append(dict(epoch=e,rules=[],trace=[],candidate_count=0,pool_count=0,work=0))
            else:
                inp=dict(phase='fit',tables=t,epoch=e,policy=policy if policy in ('ordinary','global','fixed') else 'indexed',sealed=sealed)
                traffic.append(inp)
                def callback(q):
                    traffic.append(q)
                    if q['op']=='buy':
                        a,b=q['pair']; assert len(ev)<8 and [a,b] not in [r[0] for r in ev]
                        assert all(len(z)<=3 and all(c in next(iter(t.values())) for c in z) for z in (a,b))
                        assert [a,b] not in term
                        v=actual(training,provider,[a,b]);ev.append([[a,b],v]);r={'match':v};traffic.append(r);return r
                    assert q['op']=='state' and not st;st.append(q)
                iso.child(inp,callback)
            assert len(st)==1;states[e]=st[0];snap.write_bytes(iso.encoded(st[0]))
            assert snap.stat().st_size<=8192
            inp=dict(phase='eval',tables=t,epoch=e,policy=policy,cases=term+EXTRA)
            pred=[];iso.child(inp,lambda q:pred.append(q),snap)
            assert len(pred)==1
            traffic.extend([inp,pred[0]])
            arms[e]=dict(trace=ev,state=st[0],predictions=pred[0]['values'],
                         wire=sum(len(iso.encoded(v))+1 for v in traffic))
        snap.write_bytes(iso.encoded(states['w0']));z=[]
        inp=dict(phase='eval',tables=t,epoch='w0',policy=policy,cases=term+EXTRA)
        iso.child(inp,lambda q:z.append(q),snap)
        assert z[0]['values']==arms['w0']['predictions']
        arms['w0']['wire']+=len(iso.encoded(inp))+len(iso.encoded(z[0]))+2
        runs[policy]=arms
    truth={}
    for e,provider in WORLDS.items():
        db=sqlite3.connect(':memory:')
        # Distinct batched joins on persisted TEXT rows, preserving pair positions.
        db.executescript(f'CREATE TABLE l(i INTEGER PRIMARY KEY,x TEXT COLLATE {provider}); CREATE TABLE r(i INTEGER PRIMARY KEY,x TEXT);')
        db.executemany('INSERT INTO l VALUES (?,?)',[(i,a) for i,(a,b) in enumerate(term)])
        db.executemany('INSERT INTO r VALUES (?,?)',[(i,b) for i,(a,b) in enumerate(term)])
        got={i for (i,) in db.execute('SELECT l.i FROM l JOIN r ON l.i=r.i AND l.x=r.x')}
        truth[e]=[int(i in got) for i in range(len(term))]
    return dict(prior=SHA,sqlite=sqlite3.sqlite_version,terms=term,guards=EXTRA,sealed=sealed,runs=runs,truth=truth)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('gate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(iso.encoded(main(iso)).decode())
