import json,sys,tempfile,types,unicodedata as u
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
EPOCH='uni15';COHORT={
    'k1':lambda s:u.normalize('NFC',s),'k2':str.casefold,'k3':lambda s:u.normalize('NFKC',s),
    'k4':str.upper,'k5':str.casefold}
KINDS={'k1':'nfc','k2':'fold','k3':'nfkc','k4':'upper','k5':'fold'}
ALPHA=''.join(chr(c) for c in sorted(set(range(32,127))|set(range(160,384))|set(range(768,880))|set(range(880,1024))|set(range(0x2160,0x2180))|set(range(0xfb00,0xfb07))|set(range(0xff21,0xff5b))|{0x2126,0x212a,0x212b}))
QUAL=[list(t) for t in ['éÑ','ßğ','Σβ','aI','Áî','½¾','ＡＦ','ﬃb','uö','a\u0301']]
RAW=[list(t) for t in ['e\u0301','A\u030a','α\u0345','Å\u0301']]
def ser(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def native(i,j,fields,scope):
    z=('' if scope=='raw' else '|').join(fields)
    a,b=COHORT[j](COHORT[i](z)),COHORT[i](COHORT[j](z));return [a,b,a!=b]
def main(iso):
    def step(phase,mode=None,state=None,epoch=EPOCH,**kk):
        ip=dict(phase=phase,mode=mode,mounted=state is not None,epoch=epoch,**kk)
        replies=[];logs=[];output=[];p=iso.HERE/'state.json'
        if state is not None:
            p.write_bytes(ser(state));assert p.stat().st_size<=98304
        def handle(q):
            if q['op']!='batch':output.append(q);return
            assert phase=='teach' and not output and q['name']==list(COHORT)[len(replies)]
            r={'over':[COHORT[q['name']](c) for c in ALPHA]}
            replies.append([q,r]); logs.append(len(ser(q))+len(ser(r))+2)
            return r
        iso.child(ip,handle,p if state is not None else None)
        assert len(output)==1 and len(replies)<=5
        return dict(input=ip,out=output[0],replies=replies,wire=sum(logs)+len(ser(ip))+len(ser(output[0]))+2)
    teach=step('teach',ops=list(COHORT),alphabet=ALPHA)
    state=teach['out']
    qual=step('qual',state=state,cases=QUAL)
    qt={k:[t('|'.join(v)) for v in QUAL] for k,t in COHORT.items()}
    admitted=[k for k,v in qt.items() if v==qual['out']['out'][k]]
    assert len(admitted)>=2
    gens={m:step('generate',mode=m,state=state,epoch=EPOCH if m!='old' else 'other',admitted=admitted,alphabet=ALPHA) for m in ['indexed','ordinary','one','old']}
    def cases(proposals):
        c=[]
        for goal in proposals:
            i,j=goal['pair']
            for z in goal['examples']:
                c.extend([(i,j,['q',z,'m'],'guarded'),(i,j,[z,'m',z],'guarded')])
            c.extend([(i,j,['q','r'],'guarded'),(i,j,['§','m'],'guarded')])
        return c
    default=[('k1','k2',v,'raw') for v in RAW]
    terminals={}
    for m,g in gens.items():
        tt=cases(g['out']['goals'])+ (default if m in ('indexed','ordinary') else [])
        call=step('call',mode=m,state=state,cases=tt)
        terminals[m]=dict(call=call,native=[native(*c) for c in tt])
    m='unsafe'
    terminals[m]=dict(call=step('call',mode=m,state=state,cases=default),native=[native(*c) for c in default])
    for m in terminals:
        assert teach['wire']+qual['wire']+terminals[m]['call']['wire']+(gens[m]['wire'] if m in gens else 0)<=262144
    return dict(python=list(sys.version_info[:3]),ucd=u.unidata_version,kinds=KINDS,alphabet=ALPHA,teach=teach,qual=qual,qual_truth=qt,admitted=admitted,
                gens=gens,terminals=terminals,scalar_native=len(ALPHA)*len(COHORT),stored=len(ser(state)))
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('unigate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(ser(main(iso)).decode())
