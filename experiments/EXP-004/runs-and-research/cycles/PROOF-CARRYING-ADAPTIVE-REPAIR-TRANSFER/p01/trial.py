import hashlib,json,os,shutil,subprocess,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];G=ROOT/'W00'/'gate'
M={
 'scanA':[['rawA'],['clock']],'scanB':[['rawB'],['clock']],
 'bloom':[['scanA','scanB'],[]],'side':[['scanA','rawC'],['clock']],
 'stats':[['side'],[]],'dash':[['bloom','stats'],['clock']],
 'cache':[['rawD'],['prep']],'ops':[['cache','scanB'],['clock']],
 'viz':[['dash','ops'],['prep']],'clock':[['rawClock'],[]],
 'prep':[['rawPrep'],[]],'rank':[['stats','cache'],[]],'ledger':[['rank','ops'],[]],
}
RAW=['rawA','rawB','rawC','rawD','rawClock','rawPrep']
GOALS=['viz','ledger']
STAGES=[None,'rawClock','rawA','rawPrep','rawClock']
ARMS=('typed','ordinary_delta','refresh','flat','stale','blind-old')
START=1500000000
RECIPE="""import hashlib,sys,os
from pathlib import Path
x,*ls=sys.argv[1:]
d=hashlib.sha256(x.encode())
for v in ls:d.update(Path(v).read_bytes())
Path(x).write_text(d.hexdigest())
t=int(os.environ['STAMP']);os.utime(x,(t,t))
with open('execution','a') as f:f.write(x+'\u005cn')
"""
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def g(v):
    z=dict(M)
    if v==1:z['dash']=[['bloom','stats','clock'],[]]
    return z
def settime(p,ts):os.utime(p,(ts,ts))
def initial(d):
    d.mkdir()
    (d/'emit.py').write_text(RECIPE)
    for name in RAW:(d/name).write_text('initial:'+name);settime(d/name,START)
def fixture(d,stage):
    ts=START+10*(stage+1);v=int(stage==4);rules=g(v)
    if STAGES[stage]:
        src=d/STAGES[stage];src.write_text(src.name+':revision:'+str(stage));settime(src,ts-1)
    code=''
    for k,(a,b) in rules.items():
        code+=k+': '+' '.join(a)+(' | '+' '.join(b) if b else '')+'\n\t@python3 emit.py '+k+' '+' '.join(a)+'\n'
    (d/'Build').write_text(code)
    if (d/'execution').exists():(d/'execution').unlink()
    return ts,v
def native(d,ts,db=False,trace=False):
    args=['make','-rR','--no-print-directory','-f','Build']+(['-qp'] if db else ['--trace'] if trace else [])+GOALS
    s=subprocess.run(args,cwd=d,text=True,capture_output=True,env={**os.environ,'STAMP':str(ts),'LC_ALL':'C'},timeout=10)
    assert s.returncode in ((0,1) if db else (0,)),s.stderr
    return s.stdout
def native_rules(d,ts):
    lines={}
    for r in native(d,ts,db=True).splitlines():
        head,col,rhs=r.partition(':')
        if col and head in M:
            a,z,b=rhs.partition('|')
            lines[head]=[a.split(),b.split()]
    assert set(lines)==set(M)
    return lines
def inspect(d):
    return {n:digest((d/n).read_bytes()) for n in sorted(M)}
def run(iso,d):
    home=d/'reference';initial(home);p=iso.HERE/'model.json'
    states={};rows=[]
    for i in range(len(STAGES)):
        ts,v=fixture(home,i);meta=native_rules(home,ts)
        assert meta==g(v)
        prior={k:int((home/k).stat().st_mtime) if (home/k).exists() else None for k in sorted(set(M)|set(RAW))}
        inputs=home/'Build';before=inputs.read_text()
        clone=d/('fork'+str(i));shutil.copytree(home,clone)
        out={}
        for a in ARMS:
            res=[];ledger=[]
            def handler(m):
                if m['op']=='out':res.append(m);return
                assert not res and not ledger and m['op']=='metadata'
                take=m['targets']
                assert take is None or take==['dash'] and v==1
                y=dict(version=v,rules=meta if take is None else {k:meta[k] for k in take})
                ledger.append(dict(req=m,reply=y,wire=len(enc(m))+len(enc(y))+2)); return y
            if i:p.write_bytes(enc(states[a]))
            # Fit on the initial scope, with the same first registry acquisition for all arms.
            mode='typed' if i==0 and a in ('stale','blind-old') else a
            iso.child(dict(phase='fit' if i==0 else 'plan',mode=mode,version=v,affected=['dash'] if v else [],
                           mtime=prior,stamp=ts,goals=GOALS),handler,p if i else None)
            assert len(res)==1
            states[a]=res[0]['new'];plan=res[0]['plan'];x=d/('trial'+str(i)+'-'+a)
            if plan is not None:
                shutil.copytree(clone,x)
                for t in plan:
                    assert t in M
                    subprocess.run(['python3','emit.py',t,*meta[t][0]],cwd=x,env={**os.environ,'STAMP':str(ts)},check=True,timeout=4)
                observed=inspect(x)
            else:observed=None
            out[a]=dict(plan=plan,snapshot=states[a],ledger=ledger,output=observed)
        native(home,ts,trace=True)
        built=(home/'execution').read_text().splitlines()
        for a in ARMS:
            assert sum(m['wire'] for r in rows for m in r['arms'][a]['ledger'])+sum(m['wire'] for m in out[a]['ledger'])<=4096
        rows.append(dict(stage=i,mtime=prior,native=built,hashes=inspect(home),makefile=before,arms=out))
    return dict(stages=rows,make='4.4.1',goals=GOALS,raw=RAW)
if __name__=='__main__':
    assert 'GNU Make 4.4.1' in subprocess.check_output(['make','--version'],text=True)
    sys.path.insert(0,str(G));iso=types.ModuleType('makegate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);iso.HERE=d;(d/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(run(iso,d)).decode())
