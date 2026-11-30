import json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(x):send(dict(op='query',**x));return json.loads(input())
def primitive(k,x):
    return {'array':lambda: isinstance(x,list),
            'string':lambda: isinstance(x,str),
            'integer':lambda: type(x) is int or type(x) is float and x.is_integer()}[k]()
phase=r['phase']
if phase=='oldfit':
    p={}
    for k in ('A','I'):
        points=r['teach']
        obs=[ask(dict(slot=k,x=x))['value'] for x in points]
        pool=[t for t in ('array','integer','string') if [primitive(t,x) for x in points]==obs]
        assert len(pool)==1;p[k]=pool[0]
    send(dict(op='commit',program=dict(old=p,mode=None,epoch=r['epoch'])))
else:
    p=json.load(open('/snapshot.json'))
    if phase=='extend':
        a=r['arm'];pool=['legacy','conjoin'];costs=[]
        def predict(k,x):
            base=primitive(p['old']['I'],x)
            return base and (k=='legacy' or x>=r['minimum'])
        if a=='declared':
            ans=r['declaration']
        else:
            if a in ('active','stale'):
                x=next(v for v in r['menu'] if primitive(p['old']['I'],v) and v<r['minimum'])
            elif a=='ordinary':
                x=min(r['menu'],key=lambda v:max([sum(predict(k,v)==y for k in pool) for y in (False,True)]))
            else:x=10
            resp=ask(dict(x=x))
            if resp['epoch']==p['epoch']:pool=[k for k in pool if predict(k,x)==resp['value']]
            ans='legacy' if a=='unsafe' else pool[0] if len(pool)==1 and resp['epoch']==p['epoch'] else None
        send(dict(op='commit',program=dict(p,mode=ans),candidates=pool))
    else:
        kind=r['kind'];vals=r['items']
        if kind=='old':
            out=[primitive(p['old'][k],x) for k,x in vals]
        elif kind=='official' and p['mode'] and p['epoch']==r['epoch']:
            out=[]
            for v in vals:
                ok=primitive(p['old']['A'],v)
                out.append(ok and (p['mode']=='legacy' or len(v)<=r['maximum']))
        else:out=[None]*len(vals)
        send(dict(op='predictions',out=out))
