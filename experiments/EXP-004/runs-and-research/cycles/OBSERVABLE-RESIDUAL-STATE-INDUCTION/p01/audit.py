import base64,csv,hashlib,itertools,json,lzma,sys
from collections import Counter
from pathlib import Path
z=json.loads(Path(sys.argv[1]).read_bytes())
A=list('ADQ');source=Path(__file__).resolve().parents[2]/'CONTRAST-DRIVEN-REPRESENTATION-REPAIR/p01/results/primary.json.xz.b64'
p=lzma.decompress(base64.b64decode(source.read_bytes()))
assert hashlib.sha256(p).hexdigest()==z['prior'];old=json.loads(p)
dev=[''.join(k) for n in range(6) for k in itertools.product(A,repeat=n)]
term=[''.join(k) for n in (6,7) for k in itertools.product(A,repeat=n)]+['U','AAAAAAAA']
assert z['terminal']==term and len(dev)==364 and len(term)==2918
def obs(w,attrs,l):
    d,q,f=attrs;p=w.replace('A',l).replace('D',d).replace('Q',q) if q not in 'ADQ' and d not in 'ADQ' else None
    out=[]
    for line in [p,p+d]:
        try:out.append(len(list(csv.reader([line],delimiter=d,quotechar=q,strict=f))[0]))
        except csv.Error:out.append('E')
    return out
def val(p):return 'E' if 'E' in p else p[1]-p[0]
def evalgraph(g,w):
    i=0
    for k in w:i=g['trans'][i][k]
    return g['out'][i]
def size(q):return len(json.dumps(q,sort_keys=True,separators=(',',':')).encode())+1
report={}
for sc,l in z['scopes'].items():
    attrs=l['definition'];assert attrs==old['scopes'][sc]['definition'] and l['prior_observations']==9
    gold=[val(obs(w,attrs,'m')) for w in term[:-2]]
    assert gold==l['truth']
    dy={w:val(obs(w,attrs,'a')) for w in dev}
    r={}
    for n,item in l['rows'].items():
        warm=item['warm'];state=item['state'];g=state['graph'];call=item['call'];q=Counter();count=Counter()
        assert call[-2:]==[None,None] and len(call)==len(term)
        for w,yp,y in zip(term,call,gold):
            xp=evalgraph(g,w) if g is not None else 1 if warm and 'Q' not in w else None
            assert xp==yp
            q['refuse' if yp is None else 'exact' if yp==y else 'wrong']+=1
        exams=[];seen={};logic=0
        def get(w,k):
            seen.setdefault(w,k);return dy[w]
        for req,ans,sz in item['traffic']:
            assert sz==size(req)+size(ans);logic+=sz;count[req['op']]+=1
            if 'deny' in ans:continue
            if req['op']=='member':
                w=req['word'];assert w in dy and ans['value']==get(w,'member')
                assert not (warm and w and 'Q' not in w)
            else:
                gx=req['graph'];witness=next((w for w in dev if evalgraph(gx,w)!=get(w,'conform')),None)
                assert ans=={'witness':witness};exams.append(witness)
        assert exams==item['exam']
        for w in state['inferred']:assert warm and w and 'Q' not in w and dy[w]==1
        assert item['obs']=={w:[k,obs(w,attrs,'a')] for w,k in seen.items()}
        assert item['wire']==logic+sum(size(v) for v in
              [{'phase':'fit','alphabet':A,'mode':item['mode'],'warm':warm},
               {'op':'state','state':state},{'phase':'eval','alphabet':A,'tests':term},
               {'op':'prediction','values':call}])
        assert (g is not None)==bool(exams and exams[-1] is None)
        if n!='clamp':assert q=={'exact':2916}
        elif g is None:assert q['wrong']==0 and q['refuse']>0
        r[n]=dict(endpoints=q,learned_states=len(g['out']) if g else 0,history=state['history'],
             logical=count,physical_first=Counter(seen.values()),real_native_scalar_calls=2*len(seen),
             inherited_plain_derivations=len(state['inferred']),wire=item['wire'],snapshot=size(state)-1,
             stop=state['reason'])
    report[sc]=r
print(json.dumps(dict(metrics=report,evaluator=list(sys.version_info[:3]),teacher=z['version']),sort_keys=True,indent=2))
