import hashlib,itertools,json,re,shlex,sys,tempfile,types
from decimal import Context,Decimal,InvalidOperation
from pathlib import Path
P=Path(__file__).resolve().parent
PIN='6d573bae1cd40b58403adad689c9c3dbe9331b2d4a046c4fe22d2849f05307cd'
VERSION='decimal-p9-v1'
CTX=(9,'half_up',-383,384)
G=P.parents[2]/'W00/gate'
ARMS=['construct','ordinary','fixed']
BOOTS=[dict(op='mul',a='1.25',b='2'),dict(op='add',a='2.5',b='0.25')]
def enc(x):return json.dumps(x,separators=(',',':'),sort_keys=True).encode()
def sha(o):return hashlib.sha256(o).hexdigest()
def canon(x):return str(Context(512).normalize(x)) if x else '0'
def make(z):return Context(prec=z[0],rounding='ROUND_'+z[1].upper(),Emin=z[2],Emax=z[3],traps=[])
def key(row):return tuple(map(Decimal,row[:3]))+tuple(row[3:])
def allowed():
    out=set(); t=make(CTX)
    for s,a,b,k in itertools.product([1,-1], map(Decimal,('1.00000001','1.00000002')),map(Decimal,('1','2','1.00000001','1.00000002')),range(4)):
        a=s*a;c=k*s-t.multiply(a,b)
        if c*s<0:out.add((a,b,c,*CTX))
    return out
def controls(row):
    t=make(row[3:]); a,b,c=map(Decimal,row[:3])
    return canon(t.add(t.multiply(a,b),c)),canon(t.fma(a,b,c))
def load(f):
    raw=Path(f).read_bytes()
    assert sha(raw)==PIN
    c={};out={}
    for line in raw.decode('latin-1').splitlines():
        s=line.split('--')[0].strip()
        if not s:continue
        if ':' in s and '->' not in s:
            x,y=s.lower().split(':',1);c[x.strip()]=y.strip();continue
        if '->' not in s:continue
        m,n=s.split('->',1)
        cid,op,*xs=shlex.split(m)
        if op.lower()!='fma' or len(xs)!=3:continue
        p,r,lo,hi=(int(c['precision']),c['rounding'],int(c['minexponent']),int(c['maxexponent']))
        if not (2<=p<=64 and r in {'half_up','half_even','half_down'} and lo<=-200 and hi>=200):continue
        try: v=[Decimal(x) for x in xs]; d=Decimal(shlex.split(n)[0])
        except InvalidOperation:continue
        if not d.is_finite() or not all(x.is_finite() and abs(x.as_tuple().exponent)<=30 and len(x.as_tuple().digits)<=32 for x in v):continue
        row=[*xs,p,r,lo,hi]
        k=key(row)
        if k not in out:out[k]=dict(id=cid,row=row,fused=canon(d))
        assert out[k]['fused']==canon(d)
    out=[o for k,o in out.items() if k not in allowed_cache]
    for o in out:
        o['split'],native=controls(o['row']); assert o['fused']==native,(o,native)
    assert len(out)>=64
    assert all(sum(o['fused']!=o['split'] and (Decimal(o['row'][2])<0)==s for o in out)>=8 for s in (False,True))
    return out
allowed_cache=allowed()
def score(p,g):
    return dict(exact=sum(x==y for x,y in zip(p,g,strict=True)),wrong=sum(x not in [None,y] for x,y in zip(p,g,strict=True)),refuse=p.count(None))
def suite(iso,f):
    cases=load(f)
    t=make(CTX)
    snap=iso.HERE/'snapshot.json'
    results=[]
    for world,arm,stale in [(*c,False) for c in itertools.product(('native','split','mixed'),ARMS)]+[('native','construct',True)]:
        trail=[]; commit=None
        def boot(m):
            nonlocal commit
            if 'commit' in m:commit=m['commit'];return
            assert m==BOOTS[len(trail)]
            a,b=map(Decimal,(m['a'],m['b']))
            ack=dict(v=VERSION,out=canon(t.multiply(a,b) if m['op']=='mul' else t.add(a,b)))
            trail.append([m,ack]);return ack
        iso.child(dict(phase='boot',version=VERSION),boot)
        assert len(trail)==2 and commit is not None
        snap.write_bytes(enc(commit)); boot_size=snap.stat().st_size; commit=None
        def fit(m):
            nonlocal commit
            if 'commit' in m:commit=m['commit'];return
            assert m['op']=='composite' and 2<=len(trail)<4 and key(m['row']) in allowed_cache
            s=Decimal(m['row'][2])<0
            assert s==(len(trail)==2)
            outs=controls(m['row'])
            v=outs[world=='native' or (world=='mixed' and s)]
            ack=dict(v='obsolete' if stale else VERSION,out=v);trail.append([m,ack])
            assert sum(len(enc(r))+1 for _,r in trail)<=256
            return ack
        iso.child(dict(phase='fit',arm=arm,version=VERSION),fit,snap)
        assert len(trail)==4 and commit is not None and commit['inspected']<=128
        snap.write_bytes(enc(commit))
        got={}
        def check(m):
            assert not got;got.update(m)
        iso.child(dict(phase='score',rows=[o['row'] for o in cases],version=VERSION),check,snap)
        assert got['old']==['3','1.25']
        native=[o['fused'] for o in cases]
        goal=[o['fused'] if world=='native' or (world=='mixed' and Decimal(o['row'][2])<0) else o['split'] for o in cases]
        ps=got['out'];pick=[i for i,o in enumerate(cases) if o['fused']!=o['split']]
        policy=score(ps,goal); normative=score(ps,native)
        disputed=score([ps[i] for i in pick],[goal[i] for i in pick])
        pooled=score(native,goal) if world=='mixed' else None
        results.append(dict(world=world,arm=arm,stale=stale,trail=trail,commit=commit,old=got['old'],out=ps,policy=policy,normative=normative,disputed=disputed,
          unsafe_pool_first_fused=pooled,query_bytes=sum(len(enc(req))+1 for req,_ in trail),receipt_bytes=sum(len(enc(r))+1 for _,r in trail),
          boot_bytes=boot_size,stored_bytes=snap.stat().st_size))
    return dict(fixture=PIN,cases=cases,results=results)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('fma_gate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as tmp:
        iso.HERE=Path(tmp);(iso.HERE/'learner.py').write_bytes((P/'learner.py').read_bytes())
        print(enc(suite(iso,sys.argv[1])).decode())
