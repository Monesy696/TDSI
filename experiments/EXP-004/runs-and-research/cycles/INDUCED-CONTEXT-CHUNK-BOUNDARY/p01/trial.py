import base64,hashlib,json,lzma,sys,tempfile,types,unicodedata as u
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
V=R/'cycles'/'COMPOSED-QUESTIONS-UNICODE-ORDER'/'p01'
PRIOR='5c11d29195c0bc11cb9a700bf8e3e95f7a242b74ec59ec7c26a59448d8d28ce3'
EPOCH='uni15';CONTROL='\u0344'
ARMS=['indexed','ordinary','none','fixed','blind','stale']
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def main(iso):
    raw=lzma.decompress(base64.b64decode((V/'results'/'primary.json.xz.b64').read_bytes()))
    assert hashlib.sha256(raw).hexdigest()==PRIOR
    old=json.loads(raw);assert old['ucd']==u.unidata_version and len(old['admitted'])==5
    old_table=old['teach']['out']['tables'];oldcases=[(x,y) for x,y in zip(old['terminals']['indexed']['call']['input']['cases'],old['terminals']['indexed']['native']) if x[-1]=='guarded']
    assert len(oldcases)==22
    core=dict(epoch=EPOCH,tables=old_table,proposals=old['gens']['indexed']['out']['goals'])
    cases=[dict(type='old',pair=c[:2],f=c[2]) for c,_ in oldcases]
    for v in ['\u03d2\u0301','\u03d2\u0308']:
        cases.extend(dict(type='new',f=f) for f in ([v],['q',v,'m'],[v,'n',v]))
    cases.extend([dict(type='unknown',f=['n','e\u0301','q']),dict(type='exclude',f=['q','\u0308\u0301','n'])])
    def native(r):
        text='|'.join(r['f']);n=lambda v:u.normalize('NFC',v);k=lambda v:u.normalize('NFKC',v)
        if r['type']=='exclude':return [n(text)]
        if r['type']=='old':
            ops={'k1':n,'k2':str.casefold,'k3':k,'k4':str.upper}
            a,b=map(ops.__getitem__,r['pair']);l,h=b(a(text)),a(b(text))
            return [l,h,l!=h]
        l,h=k(text.casefold()),k(text).casefold();return [n(text),l,h,l!=h]
    def step(phase,arm,v,**info):
        ip=dict(phase=phase,epoch=EPOCH,arm=arm,**info);trace=[];out=[]
        snap=iso.HERE/'snapshot.json';snap.write_bytes(enc(v));assert snap.stat().st_size<=98304
        def receive(m):
            if m['op']!='nfd':out.append(m);return
            assert phase=='fit' and not out and len(trace)<4 and m['arg'] in old['alphabet']
            q=m['arg'];d=u.normalize('NFD',q)
            p={'epoch':'old14' if arm=='stale' and q=='\u03d4' else EPOCH,'decomp':d}
            trace.append([m,p,len(enc(m))+len(enc(p))+2]);return p
        iso.child(ip,receive,snap);assert len(out)==1
        ipc=sum(q[2] for q in trace)
        return dict(input=ip,output=out[0],receipts=trace,ipc=ipc,wire=ipc+len(enc(ip))+len(enc(out[0]))+2,mounted_bytes=snap.stat().st_size)
    results={};truth=[native(z) for z in cases];assert truth[:22]==[y for _,y in oldcases]
    for arm in ARMS:
        fit=step('fit',arm,core,alphabet=old['alphabet'],control=CONTROL)
        tst=step('terminal',arm,{**core,'model':fit['output']['state']},cases=cases)
        assert fit['ipc']<=4096 and fit['wire']+tst['wire']<=131072
        results[arm]=dict(fit=fit,terminal=tst)
    return dict(results=results,truth=truth,prior=PRIOR,old_scalar_reused=old['scalar_native'],ucd=u.unidata_version)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('chunkgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(main(iso)).decode())
