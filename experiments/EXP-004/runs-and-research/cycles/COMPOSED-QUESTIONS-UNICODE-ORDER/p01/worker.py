import itertools,json
def say(q):print(json.dumps(q,sort_keys=True,separators=(',',':')),flush=True)
def rec():return json.loads(input())
x=rec();phase=x['phase'];s=None
if x.get('mounted'):
    with open('/snapshot.json') as f:s=json.load(f)
def mapstr(t,z):
    try:return ''.join(t[k] for k in z)
    except KeyError:return None
def one(t,fields,sep):return mapstr(t,sep.join(fields))
def ordered(t,f,z):
    v=t.get(z)
    return f.get(v) if v is not None and len(v)==1 else None
def lifted(t,f,z):
    v=mapstr(t,z)
    return None if v is None else mapstr(f,v)
def compare(a,b,z):
    u,v=ordered(a,b,z),ordered(b,a,z)
    return None if u is None or v is None else [u,v,u!=v]
if phase=='teach':
    tables={}
    for k in x['ops']:
        say(dict(op='batch',name=k))
        o=rec()
        assert len(o['over'])==len(x['alphabet'])
        tables[k]=dict(zip(x['alphabet'],o['over']))
    say(dict(op='state',epoch=x['epoch'],tables=tables))
elif phase=='qual':
    o={k:[one(t,f,'|') for f in x['cases']] for k,t in s['tables'].items()}
    say(dict(op='qualification',out=o))
elif phase=='generate':
    mode=x['mode'];alphabet=x['alphabet'];by={}
    if s['epoch']==x['epoch']:
        for k in sorted(x['admitted']):
            t=s['tables'][k];sk=tuple(t[c] for c in alphabet)
            by.setdefault(sk,[]).append(k)
    ids=sorted(v[0] for v in by.values())
    if mode=='one':ids=ids[:1]
    rows=[];solutions=[];prior={}
    for i,j in itertools.combinations(ids,2):
        t,u=s['tables'][i],s['tables'][j]
        out=[]
        if mode=='ordinary':
            forward=[u.get(t[c]) for c in alphabet];rev=[t.get(u[c]) for c in alphabet]
            out=[None if a is None or b is None else a!=b for a,b in zip(forward,rev)]
        else:
            for c in alphabet:
                v=compare(t,u,c);out.append(None if v is None else v[2])
        pair=[i,j];key=tuple(out);yes=[c for c,p in zip(alphabet,out) if p is True]
        origin=None
        if yes:
            origin=prior.get(key)
            if origin is None:
                prior[key]=pair
                solutions.append({'pair':pair,'examples':yes[:3]})
        rows.append(dict(pair=pair,profile=out,duplicate=origin))
    say(dict(op='proposals',classes=sorted(by.values()),rows=rows,goals=solutions,cell_checks=len(rows)*len(alphabet)))
elif phase=='call':
    out=[]
    for i,j,fields,scope in x['cases']:
        if (scope=='raw' and x['mode']!='unsafe') or s['epoch']!=x['epoch']:
            v=None
        else:
            a,b=s['tables'][i],s['tables'][j]
            if scope=='raw':
                u,w=lifted(a,b,''.join(fields)),lifted(b,a,''.join(fields))
            else:
                z=[compare(a,b,c) for c in fields]
                u,w=(None,None) if any(t is None for t in z) else ('|'.join(t[0] for t in z),'|'.join(t[1] for t in z))
            v=None if u is None or w is None else [u,w,u!=w]
        out.append(v)
    say(dict(op='results',out=out))
