import base64,hashlib,io,itertools,json,lzma,sys,tarfile
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes());p=Path(sys.argv[2]);F=Path(__file__).resolve().parents[2]/'UNEQUAL-VALUE-DELAYED-EXTERNAL-OBSERVATION/p01/results/source-files.tar.xz.b64'
# Separate decoding/decision implementation, no import from either worker/controller.
tar=tarfile.open(fileobj=io.BytesIO(lzma.decompress(base64.b64decode(F.read_bytes()))));out={}
def e(q):return json.dumps(q,sort_keys=True,separators=(',',':')).encode()
def val(s,g):
    w={'P':2,'M':1,'E':1,'G':4 if g=='B' else 1}
    return sum(w[k] for k in s)+int(g=='A' and {'E','M'}<=set(s))*3
for event,z in r.items():
    raw={k:(p/(event+'-'+k+'.json')).read_bytes() for k in 'EG'}
    for k,q in [('P','pager'),('M','contour'),('O','alert')]:raw[k]=tar.extractfile(event+'-'+q+'.json').read()
    es,gs,ms,ps,old=[json.loads(raw[k]) for k in 'EGMPO']
    d={'E':dict(zip(map(str,es['population_exposure']['mmi']),es['population_exposure']['aggregated_exposure'])),
       'P':ps['empirical_economic']['total_dollars']}
    for k,v in [('M',ms),('G',gs)]:
        d[k]={str(f['properties']['value']).removesuffix('.0') if k=='M' else str(float(f['properties']['value'])):
              len(tuple(f['geometry']['coordinates'])) for f in v['features']}
    s={};options=[list(k) for n in range(3) for k in itertools.combinations('GMP',n)]
    families={}
    for r0 in z['rows']:
        fp=(r0['prob'],r0['mode'],r0['stale']);ss=s.setdefault('/'.join(map(str,fp)),dict(total=0,bytes=0,wire=0,plans={},n=0))
        sig=r0['signal'];plan=r0['plan'];logs=r0['log']
        assert plan==[x['key'] for x in logs] and len(plan)<=2 and sum(len(raw[k]) for k in plan)<=z['cap']
        left=['E'] if 'E'in plan else []
        q=[left+u for u in options if len(left+u)<=2 and sum(len(raw[k]) for k in left+u)<=z['cap']]
        win=lambda seq,yy:max(val(m,yy) for m in seq)
        def reachable(pre):
            return [pre+u for u in options if len(pre+u)<=2 and sum(len(raw[k]) for k in pre+u)<=z['cap']]
        if r0['mode']!='masked':
            assert val(plan,sig)==win(q,sig)
            a=r0['prob'];pred=lambda pre:a*win(reachable(pre),'A')+(4-a)*win(reachable(pre),'B')
            assert pred(left)==max(pred([]),pred(['E']))
        actual=[r['key'] for r in logs if r['epoch']==event]
        answer=r0['call'];assert answer['acquired']==sorted(actual)
        assert answer['old']==[old[k]['level'] for k in ('fatality','economic')]
        for k,ks in z['tasks'].items():
            expect=d[k] if k=='P' and k in actual else None if k=='P' else [d[k].get(x) if k in actual else None for x in ks]
            assert answer['data'][k]==expect
        ks=z['tasks']['M'];joint=[None if not {'M','E'}<=set(actual) or sig!='A' or k not in d['M'] else [d['E'][k],d['M'][k]] for k in ks]
        assert joint==answer['data']['joint']
        for l in logs:
            k=l['key'];assert l['size']==len(raw[k]) and l['sha']==hashlib.sha256(raw[k]).hexdigest()
            w=len(e(dict(op='observe',key=k)))+len(e(dict(epoch=l['epoch'],body=json.loads(raw[k]))))+2;assert w==l['wire'];ss['wire']+=w
        ss['bytes']+=sum(l['size'] for l in logs)
        ss['total']+=val(actual,sig);ss['n']+=1
        t=sig+':'+''.join(plan);ss['plans'][t]=1+ss['plans'].get(t,0)
    assert s['1/typed/False']==s['1/ordinary/False'] and s['3/typed/False']==s['3/ordinary/False']
    assert s['3/typed/False']['total']==20 and s['3/masked/False']['total']==17
    assert s['1/typed/False']['total']==21 and s['3/typed/True']['total']==1
    out[event]=dict(result=s,cap=z['cap'],cost=z['cost'])
print(json.dumps(out,sort_keys=True,indent=2))
