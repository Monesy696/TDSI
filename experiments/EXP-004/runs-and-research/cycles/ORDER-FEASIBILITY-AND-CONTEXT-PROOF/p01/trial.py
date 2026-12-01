import base64,hashlib,json,lzma,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];G=ROOT/'W00'/'gate'
PRE='8b90ca95227034fab7d44563595c06e3beeceb51a3cbdce21dab53c3c7667790'
DDL='CREATE TABLE claim(id INTEGER PRIMARY KEY AUTOINCREMENT,req TEXT UNIQUE,UNIQUE(id,req));CREATE TABLE companion(id INTEGER,req TEXT UNIQUE,FOREIGN KEY (id,req) REFERENCES claim(id,req));'
INSERT='INSERT INTO claim(req) VALUES (?) ON CONFLICT(req) DO NOTHING'
E='issued-in-claim-v1'
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def ebytes(q):return len(enc(q))+1
def open_case(f,seed):
    a=sqlite3.connect(f,isolation_level=None);w=sqlite3.connect(f,isolation_level=None)
    a.execute('PRAGMA foreign_keys=ON');w.execute('PRAGMA foreign_keys=ON')
    a.executescript(DDL)
    if seed:a.execute('INSERT INTO claim(id,req) VALUES(70,?)',('previous',))
    return a,w
def preflight():
    n=ROOT/'cycles/CONTEXT-INDEXED-PROOF-REINVESTMENT/p01/results/primary.json.xz.b64'
    x=lzma.decompress(base64.b64decode(n.read_bytes()));assert hashlib.sha256(x).hexdigest()==PRE
    assert json.loads(x)['arms']['typed']['state']['base']=='statement'
def run(iso):
    preflight();teach=[];prog=[]
    def train(i):
        a,w=open_case(iso.HERE/('fit'+str(i)+'.db'),False)
        xs=[q for q, in a.execute('SELECT id FROM claim ORDER BY id')]
        if i:w.execute('INSERT INTO claim(req) VALUES(?)',('intervening',))
        row=a.execute(INSERT+' RETURNING id,req',('calibration',)).fetchone()
        assert row; a.close();w.close()
        return dict(early=xs,id=row[0])
    def training(m):
        if m['op']=='commit':prog.append(m['model']);return
        i=m['i'];assert m['op']=='calibrate' and not prog and i==len(teach)
        y=train(i);teach.append(dict(request=m,reply=y,wire=ebytes(m)+ebytes(y)));return y
    iso.child(dict(phase='fit'),training)
    assert len(prog)==1
    state=iso.HERE/'candidate.json';state.write_bytes(enc(prog[0]))
    rows={}
    for arm in ('typed','ordinary','sql_bound','fixed'):
        cases={}
        for kind in ('clean','shift','noop','stale'):
            req='heldout-'+kind
            a,w=open_case(iso.HERE/(arm+'-'+kind+'.db'),True)
            ledger=[];sql=[]
            def call(s,p=()):
                cursor=a.execute(s,p)
                out=cursor.fetchall() if cursor.description else []
                sql.append(dict(query=s,params=p,output=out));return out
            before=[v for v, in call('SELECT id FROM claim ORDER BY id')]
            if kind in ('shift','noop'):w.execute('INSERT INTO claim(req) VALUES(?)',(req if kind=='noop' else 'intervening',))
            w.close();call('BEGIN')
            got=[];terminal=[]
            def handle(m):
                op=m['op']
                if op=='claim':
                    assert not got and not terminal and m['request']==req
                    z=call(INSERT+' RETURNING id,req',(req,));got.append(z[0] if z else None)
                    y=dict(row=got[0],epoch='obsolete' if kind=='stale' else E)
                    ledger.append(dict(request=m,reply=y,wire=ebytes(m)+ebytes(y)));return y
                assert not terminal and got
                ledger.append(dict(request=m,reply=None,wire=ebytes(m)));terminal.append(m)
            state_change='commit'
            try:
                if arm=='sql_bound':
                    call(INSERT,(req,))
                    call('INSERT INTO companion SELECT last_insert_rowid(),? WHERE changes()=1',(req,))
                else:
                    iso.child(dict(phase='test',arm=arm,request=req,early=before),handle,state)
                    m,=terminal
                    if m['op']=='attach':call('INSERT INTO companion VALUES (?,?)',(m['id'],m['request']))
                    elif m['op']=='deny':state_change='refused';call('ROLLBACK')
                    else:assert m['op']=='none' and got==[None]
                if state_change=='commit':call('COMMIT')
            except sqlite3.IntegrityError:
                state_change='integrity-rejected';a.execute('ROLLBACK');sql.append(dict(query='ROLLBACK',params=[],output=[]))
            # Evidence independent from actor transaction connection; no feedback.
            p=Path(iso.HERE)/(arm+'-'+kind+'.db')
            end=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
            final=[end.execute('SELECT id,req FROM '+t+' ORDER BY id').fetchall() for t in ('claim','companion')]
            independent=end.execute('SELECT c.id,c.req FROM claim c JOIN companion d USING(id,req) WHERE c.req=?',(req,)).fetchall()
            integrity=end.execute('PRAGMA foreign_key_check').fetchall()
            end.close();a.close()
            cases[kind]=dict(early=before,log=ledger,actor=sql,writer_action=kind in ('shift','noop'),returned=got[0] if got else None,
                             state_change=state_change,final=final,joined=independent,integrity=integrity)
        rows[arm]=cases
    return dict(arms=rows,learned=prog[0],training=teach,sqlite=sqlite3.sqlite_version,reinforced_from=PRE)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('returngate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(run(iso)).decode())
