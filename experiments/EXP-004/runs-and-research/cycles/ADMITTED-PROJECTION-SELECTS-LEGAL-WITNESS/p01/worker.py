import itertools,json,sys
def wire(x):print(json.dumps(x,separators=(',',':'),sort_keys=True),flush=True)
def read():return json.loads(input())
def obs(row):
    wire(dict(op='read',row=row))
    return read()
x=read();phase=x['phase']
model=None
if x['mounted']:
    with open('/snapshot.json') as f:model=json.load(f)
if phase=='old':
    vals={}
    for g in x['groups']:
        r=obs(g);assert r['epoch']==x['old']
        vals[g]=r['v']
    wire(dict(op='model',old=x['old'],map=vals,new=None,polarity=None,checks=0))
elif phase=='fit':
    seen=None if model is None else model['map']
    groups=x['groups'];arm=x['arm']
    checks=0
    if arm in ('ordinary','nomap'):
        maps=[tuple(seen[g] for g in groups)] if seen is not None else list(set(itertools.permutations((0,0,1,1))))
        worlds=[(s,p) for s in maps for p in (0,1)]
        vectors=[[s[i]*(s[i]^p) for s,p in worlds] for i in range(len(groups))]
        i=min(range(len(groups)),key=lambda i:(max(vectors[i].count(0),vectors[i].count(1)),groups[i]))
        checks+=len(worlds)*len(groups)
        receipt=obs(groups[i]);options={t for t,y in zip(worlds,vectors[i]) if y==receipt['v']}
        checks+=len(worlds)
        if receipt['epoch']==x['new'] and len(options)==1:
            (part,polarity),=options
            seen=dict(zip(groups,part))
        else:polarity=None
    else:
        g=groups[0] if arm=='fixed' else next(g for g in groups if seen[g])
        checks=groups.index(g)+1
        receipt=obs(g)
        polarity=seen[g]^receipt['v'] if seen[g] and receipt['epoch']==x['new'] else None
        if arm=='overrun':
            denied=obs(g);assert denied=={'deny':'budget'}
    wire(dict(op='model',old=x['old'] if seen else None,map=seen,new=x['new'] if polarity is not None else None,polarity=polarity,checks=checks))
elif phase=='call':
    out=[]
    for group,col in x['cases']:
        if col is None: v=model['map'][group] if model['old']==x['old'] and model['map'] else None
        else:v=model['map'][group]^col^model['polarity'] if model['new']==x['new'] and model['map'] else None
        out.append(v)
    wire(dict(op='prediction',out=out))
else:raise AssertionError(phase)
