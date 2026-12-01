import base64,csv,hashlib,itertools,json,lzma,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
prior='1a9693b6b59a18db0d996e090353ca34c7f9f626252d1b4e3704bf42a9abf09b'
A=list('ADQ');modes=[('suffix-warm','suffix',True),('prefix-warm','prefix',True),('suffix-cold','suffix',False),('prefix-cold','prefix',False),('clamp','suffix',True)]
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def words(a,b):
    return [''.join(u) for i in range(a,b+1) for u in itertools.product(A,repeat=i)]
def evolve(h,w):
    s=0
    for k in w:s=h['trans'][s][k]
    return h['out'][s]
def raw_obs(w,d,q,s,letter):
    w=w.translate(str.maketrans(dict(A=letter,D=d,Q=q)));a=[]
    for p in (w,w+d):
        try:a.append(len(next(csv.reader([p],delimiter=d,quotechar=q,strict=s))))
        except csv.Error:a.append('E')
    return a
def value(o):return 'E' if 'E' in o else o[1]-o[0]
def main(iso):
    vp=R/'cycles/CONTRAST-DRIVEN-REPRESENTATION-REPAIR/p01/results/primary.json.xz.b64'
    raw=lzma.decompress(base64.b64decode(vp.read_bytes()));assert hashlib.sha256(raw).hexdigest()==prior
    old=json.loads(raw);dev=words(0,5);term=words(6,7)+['U','AAAAAAAA']
    result={}
    for scope,z in old['scopes'].items():
        vals=z['rows']['indexed']['fit']['out']['state'];d,q,strict=z['definition']
        assert (d,q)==(vals['sep'],vals['q'])
        rr={}
        for name,mode,warm in modes:
            trace=[];reply=[];seen={};exam=[];ct={'member':0,'conform':0}
            def get(w,kind):
                if w not in seen:
                    seen[w]=[kind,raw_obs(w,d,q,strict,'a')]
                return value(seen[w][1])
            def handle(r0):
                op=r0['op']
                if op not in ct:reply.append(r0);return
                assert not reply
                ct[op]+=1
                if op=='member':
                    w=r0['word']
                    if ct[op]>(8 if name=='clamp' else 200):ans={'deny':'read-cap'}
                    elif w not in dev:ans={'deny':'horizon'}
                    else:ans={'value':get(w,op)}
                elif ct[op]>12:ans={'deny':'round-cap'}
                else:
                    h=r0['graph'];witness=None
                    for w in dev:
                        if evolve(h,w)!=get(w,op):witness=w;break
                    exam.append(witness);ans={'witness':witness}
                trace.append([r0,ans,len(enc(r0))+len(enc(ans))+2]);return ans
            inp={'phase':'fit','alphabet':A,'mode':mode,'warm':warm}
            iso.child(inp,handle);assert len(reply)==1
            final=reply[0]['state'];sp=iso.HERE/'s.json';sp.write_bytes(enc(final));assert sp.stat().st_size<=16384
            assert len(seen)<=364
            logs=[];inpt={'phase':'eval','alphabet':A,'tests':term}
            iso.child(inpt,lambda p:logs.append(p),sp);assert len(logs)==1
            cost=sum(n for _,_,n in trace)+sum(len(enc(o))+1 for o in (inp,reply[0],inpt,logs[0]))
            assert cost<=262144
            rr[name]=dict(warm=warm,mode=mode,traffic=trace,obs=seen,exam=exam,state=final,wire=cost,call=logs[0]['values'])
        tg=[value(raw_obs(w,d,q,strict,'m')) for w in term[:-2]]
        result[scope]=dict(definition=z['definition'],prior_observations=len(z['old']['trace'])+len(z['rows']['indexed']['fit']['trace']),rows=rr,truth=tg)
    return dict(version=list(sys.version_info[:3]),prior=prior,dev_max=5,terminal=term,scopes=result)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('resgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(main(iso)).decode())
