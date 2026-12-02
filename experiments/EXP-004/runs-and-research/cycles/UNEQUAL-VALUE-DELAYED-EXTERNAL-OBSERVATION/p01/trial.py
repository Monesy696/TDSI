import hashlib,json,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def source(root):
    result={}
    for ln in (P/'manifest.tsv').read_text().splitlines():
        k,url,size,sha=ln.split('\t');b=(root/(k+'.json')).read_bytes()
        assert len(b)==int(size) and h(b)==sha
        result[k]=(json.loads(b),len(b),sha)
    return result
def run(iso,B):
    programs={};state=iso.HERE/'state.json'
    for ev in ('hua','ridge'):
        (pager,pc,_),(cont,cc,_)=B[ev+'-pager'],B[ev+'-contour']
        limit=cc;assert pc<=limit<pc+cc<=100000
        keys=['TW','CN','ZZ'] if ev=='hua' else ['US','MX','ZZ']
        req={'f':keys,'d':keys,**{k:['3.5','5.5','7.0','99.0'] for k in ('lines','vertices','minLon','maxLat')}}
        baseline=[]
        def open1(x):
            if x['op']=='model':baseline.append(x['state']);return
            v,n,sha=B[ev+'-alert'];assert x==dict(op='observe',name='alert') and not baseline
            meta=dict(scope=ev,body=v)
            open1.cost=dict(n=n,sha=sha,wire=len(enc(x))+len(enc(meta))+2)
            return meta
        iso.child(dict(phase='old'),open1);assert len(baseline)==1
        states=[]
        for u in (1,3):
            for slot in range(4):
                for arm in ('typed','exact','density','wait'):
                    states.append((u,slot,arm,False))
        states.append((3,0,'typed',True))
        rows=[]
        for u,slot,arm,stale in states:
            log=[];sz=0;wire=0
            def phase(k,s):
                nonlocal sz,wire
                rer=[];state.write_bytes(enc(s))
                def cb(q):
                    nonlocal sz,wire
                    if q['op']!='observe':rer.append(q);return
                    name=q['name'];assert not rer and not log and (k,name) in [('buy','pager'),('late','contour')]
                    b,n,sha=B[ev+'-'+name];assert sz+n<=limit
                    msg=dict(scope='obsolete' if stale else ev,body=b)
                    ticks=len(enc(q))+len(enc(msg))+2
                    log.append(dict(phase=k,req=q,scope=msg['scope'],n=n,sha=sha,wire=ticks))
                    wire+=ticks;sz+=n;assert wire<=150000
                    return msg
                iso.child(dict(phase=k,scope=ev,arm=arm,cost=dict(pager=pc,contour=cc),p4=u,activated=slot<u if k=='late' else False,requests=req),cb,state)
                assert len(rer)==1
                return rer[0]
            a=phase('buy',baseline[0])['state']
            b=phase('late',a)['state']
            c=phase('final',b)
            rows.append(dict(p4=u,slot=slot,arm=arm,stale=stale,choice=b['policy'],answers=c,ledger=log,
                             serialized_model=len(enc(b)),raw=sz,wire=wire))
        programs[ev]=dict(cases=rows,old=baseline[0],old_cost=open1.cost,requests=req,discretionary_limit=limit)
    return programs
if __name__=='__main__':
    s=source(Path(sys.argv[1]))
    sys.path.insert(0,str(G));iso=types.ModuleType('usgsgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(run(iso,s)).decode())
