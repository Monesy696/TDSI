import base64,hashlib,json,lzma,sys,tempfile,shutil,types
from pathlib import Path
P=Path(__file__).resolve().parent
GATE=P.parents[2]/'W00'/'gate'
MENU=[3,10,5,33,257]
ARMS=['residual','exact','orbit','cold']
WORLDS=['stable','distance','alias']
def h(b): return hashlib.sha256(b).hexdigest()
def key(x):
    c=(x>>4)&1
    return 9*c+x.bit_count()-c
def d(x):
    a,b=[i for i in range(9) if x>>i&1]
    return (a//3-b//3)**2+(a%3-b%3)**2
def source_old():
    raw=lzma.decompress(base64.b64decode((P.parent/'result'/'primary.json.xz.b64').read_bytes()))
    assert h(raw)=='5efc6c4036ea206e37f45c2fdf2ddda772200fd8de35fcadf4e1a2c2afd714a2'
    row,=[r for r in json.loads(raw) if r['case']=='highlife' and r['request']['mode']=='abstract']
    assert row['result']['outcome']=='pass'
    return row['transcript'][-1]['message']['program']
def label(x,world):
    center=(x>>4)&1
    n=sum((x>>i)&1 for i in range(9) if i!=4)
    if center: return int(n in (2,3))
    if n==2 and world!='stable':
        return int(d(x)==4 and (world!='alias' or x not in (40,130)))
    return int(n in (3,6))
def step(a,fn):
    return [fn(sum(a[((r+y)%7)*7+(c+x)%7]<<((y+1)*3+x+1)
                   for y in (-1,0,1) for x in (-1,0,1)))
            for r in range(7) for c in range(7)]
def evaluate(program,table,world,warm):
    old_wrong=None if not warm else sum(table[key(x)]!=label(x,'stable') for x in range(512))
    if program is None:
        return dict(verdict='refuse',old_wrong=old_wrong,local_wrong=[],board_mismatches=[],terminal_old_calls=0)
    assert program['kind'] in ('residual','absolute')
    calls=0
    def old(x):
        nonlocal calls
        calls+=1
        return table[key(x)]
    def predict(x):
        if key(x)!=2: return old(x)
        v=program['patch'][str(d(x))]
        return v^old(x) if program['kind']=='residual' else v
    wrong=[x for x in range(512) if x not in MENU and predict(x)!=label(x,world)]
    boards=[]
    for i,t in enumerate((36,64,96,112,128,160,192,224)):
        s=[int(hashlib.sha256(f'GQCA-02/{i}/{j}'.encode()).digest()[0]<t) for j in range(49)]
        a=b=s
        for j in range(2):
            a=step(a,predict)
            b=step(b,lambda x: label(x,world))
            boards.append(sum(u!=v for u,v in zip(a,b)))
    return dict(verdict='wrong' if wrong or any(boards) or old_wrong else 'pass',
                old_wrong=old_wrong,local_wrong=wrong,board_mismatches=boards,terminal_old_calls=calls)
def run(iso,prior,snapshot):
    result=[]
    for arm in ARMS:
        spent=0
        for world in WORLDS:
            seen=set(); trace=[]; commit=None
            def handle(msg):
                nonlocal spent,commit
                assert commit is None
                if msg['op']=='probe':
                    x=msg['x']
                    ok=type(x) is int and x in MENU and x not in seen and spent<15
                    reply={'ok':ok,'bit':label(x,world) if ok else None}
                    if ok:
                        seen.add(x);spent+=1
                    trace.append([msg,reply,spent])
                    return reply
                assert msg['op']=='commit'
                commit=msg
                trace.append([msg,None,spent])
            iso.child({'mode':arm,'menu':MENU},handle,None if arm=='cold' else snapshot)
            assert commit is not None
            result.append(dict(arm=arm,world=world,trace=trace,spent=len(seen),
                               score=evaluate(commit['program'],prior,world,arm!='cold')))
    return {'prior':prior,'rows':result}
if __name__=='__main__':
    sys.path.insert(0,str(GATE))
    iso=types.ModuleType('gqca2_iso')
    iso.__file__=str(GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as tmp:
        iso.HERE=Path(tmp)
        shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        prior=source_old()
        snapshot=iso.HERE/'prior.json'
        snapshot.write_text(json.dumps({'program':prior}))
        print(json.dumps(run(iso,prior,snapshot),sort_keys=True,separators=(',',':')))
