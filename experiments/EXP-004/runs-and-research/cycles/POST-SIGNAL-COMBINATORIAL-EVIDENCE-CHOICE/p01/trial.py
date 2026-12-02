import base64,hashlib,io,json,lzma,sys,tarfile,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
P1=R/'cycles/UNEQUAL-VALUE-DELAYED-EXTERNAL-OBSERVATION/p01'
PIN='99246000f82dfc78785c8fdae8b33ebac6cfac6f2493151bfc4e4ee4bb134311'
TASK={'E':['3','4','6','7','99'],'M':['3','4','6','7','99'],'G':['0.1','1.0','10.0','999'],'P':[]}
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def files(src):
    buf=lzma.decompress(base64.b64decode((P1/'results/source-files.tar.xz.b64').read_bytes()))
    u={}
    with tarfile.open(fileobj=io.BytesIO(buf)) as z:
        for k in ['hua','ridge']:
            for n in ('pager','contour','alert'):
                f=z.extractfile(k+'-'+n+'.json');assert f
                u[k+'-'+dict(pager='P',contour='M',alert='old')[n]]=f.read()
    for line in (P1/'manifest.tsv').read_text().splitlines():
        k,url,n,d=line.split('\t');a,b=k.split('-');raw=u[a+'-'+dict(pager='P',contour='M',alert='old')[b]];assert (len(raw),h(raw))==(int(n),d)
    for line in (P/'manifest.tsv').read_text().splitlines():
        k,url,n,d=line.split('\t');raw=(src/(k+'.json')).read_bytes();assert (len(raw),h(raw))==(int(n),d)
        u[k]=raw
    return u
def run(iso,src):
    prior=lzma.decompress(base64.b64decode((P1/'results/primary.json.xz.b64').read_bytes()));assert h(prior)==PIN
    old=json.loads(prior);u=files(src);out={};p=iso.HERE/'state.json'
    for event,cap in [('hua',30000),('ridge',90000)]:
        cost={k:len(u[event+'-'+k]) for k in 'EGMP'}
        cases=[(n,y,i,False) for n in (1,3) for i in range(4) for y in ('typed','ordinary','masked')]
        cases.append((3,'typed',0,True));res=[]
        base=old[event]['old']['old'];assert base==[json.loads(u[event+'-old'])[k]['level'] for k in ('fatality','economic')]
        for prob,mode,i,stale in cases:
            signal='A' if i<prob else 'B';log=[];raw=0
            def step(ph,q):
                nonlocal raw
                state=[];p.write_bytes(e(q))
                def cb(x):
                    nonlocal raw
                    if x['op']!='observe':state.append(x);return
                    k=x['key'];assert not state and len(log)<2 and k not in [z['key'] for z in log]
                    assert (k=='E')==(ph=='early') and ph!='call'
                    b=u[event+'-'+k];raw+=len(b);assert raw<=cap
                    y=dict(epoch='wrong-scope' if stale and k=='M' else event,body=json.loads(b))
                    log.append(dict(key=k,phase=ph,size=len(b),sha=h(b),epoch=y['epoch'],wire=len(e(x))+len(e(y))+2))
                    return y
                visible=signal if ph=='call' or ph=='late' and mode!='masked' else None
                iso.child(dict(phase=ph,mode=mode,cap=cap,cost=cost,event=event,p4=prob,signal=visible,tasks=TASK if ph=='call' else None),cb,p)
                assert len(state)==1
                return state[0]
            a=step('early',dict(old=base,data={}))['state'];b=step('late',a)['state']
            finish=step('call',b)
            res.append(dict(prob=prob,slot=i,signal=signal,mode=mode,stale=stale,plan=b['chosen'],log=log,call=finish,
                            final_bytes=len(e(b))))
        out[event]=dict(cost=cost,cap=cap,rows=res,tasks=TASK,old=base)
    return out
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('usgs2');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(run(iso,Path(sys.argv[1]))).decode())
