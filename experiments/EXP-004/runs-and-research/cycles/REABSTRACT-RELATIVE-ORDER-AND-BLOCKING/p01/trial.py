import base64,hashlib,json,lzma,sys,tempfile,types,unicodedata as u
from pathlib import Path
P=Path(__file__).resolve().parent;R=P.parents[2];G=R/'W00'/'gate'
stem=R/'cycles'
prior=dict(uni=('COMPOSED-QUESTIONS-UNICODE-ORDER','5c11d29195c0bc11cb9a700bf8e3e95f7a242b74ec59ec7c26a59448d8d28ce3'),
           chunk=('INDUCED-CONTEXT-CHUNK-BOUNDARY','aeaad6141476a475953f5e1de5b58ee96110b374eac9820522279a7094e40a18'))
B=['\u0300','\u0323'];other='\u0315'
ARMS=['indexed','ordinary','never','always','nopilot','stale']
def enc(z):return json.dumps(z,sort_keys=True,separators=(',',':')).encode()
def load(kind):
    n,h=prior[kind];p=stem/n/'p01/results/primary.json.xz.b64'
    raw=lzma.decompress(base64.b64decode(p.read_bytes()));assert hashlib.sha256(raw).hexdigest()==h
    return json.loads(raw)
def main(iso):
    uni,chunk=load('uni'),load('chunk')
    x=chunk['results']['indexed'];cs=x['terminal']['input']['cases']
    init=dict(table=uni['teach']['out']['tables'],epoch='uni15',edges=x['fit']['output']['state']['edges'])
    assert uni['ucd']==chunk['ucd']==u.unidata_version and len(init['edges'])==2
    e=sorted(w for w,_ in init['edges'])
    base=e[0][0];a,d=(w[1] for w in e)
    cases=[dict(kind='old',fields=z['f']) for z in cs if z['type']=='new']
    for block in B:
        for suffix in (block+d,d+block):
            w=base+suffix
            cases.extend([dict(kind='new',fields=[w]),dict(kind='new',fields=['q',w,'m',w])])
    cases.extend([dict(kind='unknown',fields=[base+other+d]),dict(kind='unknown',fields=[base+a+d])])
    def scored(case):
        text='|'.join(case['fields']);n=u.normalize('NFC',text)
        if case['kind']!='old':return n
        f=u.normalize('NFKC',text.casefold());b=u.normalize('NFKC',text).casefold();return [n,f,b,f!=b]
    truth=list(map(scored,cases))
    assert truth[:6]==[r for z,r in zip(cs,chunk['truth']) if z['type']=='new']
    nfd={a+c for c in [d]+B}|{c+a for c in [d]+B}
    nfc={base+c for c in B}|{base+c+a for c in B}
    def child(phase,arm,state,**kk):
        inp=dict(phase=phase,arm=arm,blockers=B,**kk);trace=[];out=[];seen=set()
        p=iso.HERE/'state.json';p.write_bytes(enc(state));assert p.stat().st_size<=98304
        def handle(m):
            op=m['op']
            if op not in ('nfd','nfc'):out.append(m);return
            assert phase=='fit' and not out and len(trace)<10
            w=m['word'];assert w in (nfd if op=='nfd' else nfc) and (op,w) not in seen;seen.add((op,w))
            val=u.normalize(op.upper(),w)
            r=dict(value=val,epoch='old14' if arm=='stale' and op=='nfd' and w==d+a else 'uni15')
            trace.append((m,r,len(enc(m))+len(enc(r))+2));return r
        iso.child(inp,handle,p);assert len(out)==1
        return dict(input=inp,output=out[0],receipts=trace,wire=len(enc(inp))+len(enc(out[0]))+2+sum(t[2] for t in trace),snapshot=p.stat().st_size)
    out={}
    for arm in ARMS:
        fit=child('fit',arm,init)
        test=child('eval',arm,{**init,'model':fit['output']['model']},cases=cases)
        assert fit['wire']+test['wire']<=65536
        out[arm]=dict(fit=fit,test=test)
    return dict(prior=prior,ucd=u.unidata_version,truth=truth,results=out,old_edges=init['edges'],blockers=B)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('ordergate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(main(iso)).decode())
