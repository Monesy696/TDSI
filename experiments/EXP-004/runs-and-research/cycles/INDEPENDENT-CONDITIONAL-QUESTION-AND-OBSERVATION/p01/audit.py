import itertools,json,sys
from collections import Counter,deque
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes())
g=r['graph'];labels=r['tokens'];cs={}
def make(n,gg):
    if n not in cs:
        ps=tuple(make(a,gg) for a in gg[n])
        ns={}
        if n in labels:
            l=labels[n]
            ns['m']=lambda self,x,v=l: ['ok',v,x]
        cs[n]=type(n,ps,ns)
    return cs[n]
def cp(g,n,a,p):
    cs.clear()
    try:q=make(n,g)()
    except TypeError:return ['impossible']
    if a is not None:
        try:q=super(cs[a],q)
        except (TypeError,KeyError):return ['outside']
    try:return q.m(p)
    except AttributeError:return ['missing']
def exact(g,n):
    """Merge eligible heads of recursively linearized parent queues."""
    if not g[n]:return [n]
    x=[exact(g,k) for k in g[n]]
    if None in x:return None
    qs=[deque(p) for p in x+[g[n]]];out=[n]
    while any(qs):
        blocked={a for q in qs for a in tuple(q)[1:]}
        ready=[q[0] for q in qs if q and q[0] not in blocked]
        if not ready:return None
        val=ready[0];out.append(val)
        for q in qs:
            if q and q[0]==val:q.popleft()
    return out
def value(g,n,a,p):
    seq=exact(g,n)
    if seq is None:return ['impossible']
    if a is not None:
        if a not in seq:return ['outside']
        seq=seq[seq.index(a)+1:]
    return next((['ok',labels[t],p] for t in seq if t in labels),['missing'])
def bytes1(a):return len(json.dumps(a,sort_keys=True,separators=(',',':')).encode())+1
def rec(x):
    wire=bytes1(x['input'])+bytes1(x['output'])
    physical=0;paid=0
    for q,a,n in x['ledger']:
        assert n==bytes1(q)+bytes1(a);wire+=n
        if 'value' not in a:assert a=={'deny':'budget'};continue
        paid+=1;physical+=bytes1(a['value'])-1
        if q['op']=='old':gg=g;rr=q['node'];p='teach'
        else:gg=g|{'Q':q['bases']};rr='Q';p='probe'
        assert a['value']==cp(gg,rr,None,p)==value(gg,rr,None,p)
    assert paid==x['paid'] and wire==x['wire']
    return physical
m={}
assert r['init']['output']['state']['labels']==labels
for arm,h in r['arms'].items():
    f,t=h['fit'],h['call'];old=r['init'];leg=r['legacy']
    assert t['paid']==leg['paid']==0 and [r['truth'][z['payload']] for z in leg['input']['cases']]==leg['output']['out']
    phys=sum(map(rec,[old,leg,f,t]));wire=sum(z['wire'] for z in [old,leg,f,t])
    vals=t['output']['out'];cases=t['input']['cases'];assert len(vals)==len(cases)==18
    s={k:Counter() for k in ['old','joint','conflict']}
    for d,q in zip(cases,vals):
        gg=g|d.get('extensions',{});n,a,p=d['root'],d['anchor'],d['payload']
        y=cp(gg,n,a,p);assert y==r['truth'][p]==value(gg,n,a,p)
        label='conflict' if y==['impossible'] else d['kind']
        s[label]['refuse' if q is None else 'exact' if q==y else 'wrong']+=1
    assert s['old']=={'exact':6}
    if arm in ('indexed','ordinary','authority','overrun'):
        assert s['joint']=={'exact':11} and s['conflict']=={'exact':1}
        assert f['paid']==(0 if arm=='authority' else 2)
    elif arm in ('fixed','stale'):
        assert s['joint']=={'refuse':11} and s['conflict']=={'refuse':1} and f['paid']==2
    else:assert s['joint']['wrong']>0
    if arm=='overrun':assert f['ledger'][2][1]=={'deny':'budget'}
    m[arm]=dict(scores=s,acq_observations=f['paid'],phys=phys,wire=wire,stored=t['snapshot'],probes=[q['bases'] for q,a,_ in f['ledger'] if 'value' in a])
assert m['indexed']['probes']==m['ordinary']['probes']
print(json.dumps(dict(metrics=m,second_cpython=list(sys.version_info[:3]),teacher_cpython=r['version']),indent=2,sort_keys=True))
