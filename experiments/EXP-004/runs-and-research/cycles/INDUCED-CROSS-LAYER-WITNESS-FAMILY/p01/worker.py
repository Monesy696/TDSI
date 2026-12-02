import itertools,json
def emit(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
x=json.loads(input()); raw=x['tables']; chars=sorted(next(iter(raw.values())))
def valid(w):return isinstance(w,str) and 0<len(w)<=12 and all(a in raw[next(iter(raw))] for a in w)
identity={c:c for c in chars}
tab=[identity]+[raw[k] for k in sorted(raw)]
def rules(global_only=False):
    if global_only:return [(0,i,i) for i in range(len(tab))]
    return list(itertools.product(range(4),range(len(tab)),range(len(tab))))
def slots(recipe):
    c,a,b=recipe
    return {s:tab[a if len(s.encode())<=c else b][s] for s in chars}
def key(t,x):return ''.join(t[c] for c in x)
def guess(t,p):return int(key(t,p[0])==key(t,p[1]))
def source(epoch,p):
    if epoch=='w0':return int(p[0]==p[1])
    if epoch=='w2':return int(p[0].rstrip(' ')==p[1].rstrip(' '))
    def ascii_lower(v):return ''.join(chr(ord(c)+32) if 'A'<=c<='Z' else c for c in v)
    return int(ascii_lower(p[0])==ascii_lower(p[1]))
if x['phase']=='fit':
    h=[];maps=[];unique=set()
    for rule in rules(x['policy']=='global'):
        m=slots(rule);k=tuple(m.values())
        if k not in unique:unique.add(k);h.append(rule);maps.append(m)
    dev=sorted(set(chars)-set(x['sealed']));devset=set(dev)
    pool=set()
    for t in maps:
        bucket={}
        for c in dev:
            k=t[c]
            bucket.setdefault(k,[]).append(c)
            if c!=k and 1<len(k)<=3 and set(k)<=devset:pool.add(tuple(sorted((c,k))))
        for b in bucket.values():pool.update(itertools.combinations(b,2))
    pool=sorted(pool)
    predictions={p:[guess(m,p) for m in maps] for p in pool}
    live=list(range(len(h)));trace=[];work=len(pool)*len(h)
    checks=[('T#','T# ')]
    for step in range(8):
        if not live:break
        if checks:w=checks.pop()
        elif not predictions:break
        else:
            keys=sorted(predictions)
            if x['policy']=='fixed':w=keys[0]
            else:
                k=[sum(predictions[p][i] for i in live) for p in keys]
                work+=len(keys)*len(live)
                if x['policy']=='ordinary':
                    ix=min(range(len(k)),key=lambda i:max(k[i],len(live)-k[i]))
                else:
                    ix=max(range(len(k)),key=lambda i:k[i]*(len(live)-k[i]))
                if k[ix] in (0,len(live)):break
                w=keys[ix]
        emit(dict(op='buy',pair=w))
        response=json.loads(input());v=response['match']
        vals=predictions.pop(w) if w in predictions else [guess(m,w) for m in maps]
        live=[i for i in live if vals[i]==v]
        trace.append([w,v,len(live)])
    emit(dict(op='state',epoch=x['epoch'],rules=[h[i] for i in live],trace=trace,
              candidate_count=len(h),pool_count=len(pool),work=work))
else:
    with open('/snapshot.json') as f:s=json.load(f)
    ts=[slots(r) for r in s['rules']] if s['epoch']==x['epoch'] or x['policy']=='blind' else []
    out=[]
    for a,b in x['cases']:
        if not (valid(a) and valid(b)):out.append(None);continue
        if x['policy']=='source':
            out.append(source(x['epoch'],(a,b)));continue
        v={guess(t,(a,b)) for t in ts}
        out.append(next(iter(v)) if len(v)==1 else None)
    emit(dict(op='predictions',values=out))
