import itertools,json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(vals):
    send(dict(op='query',x=list(vals)))
    return json.loads(input())['value']
def value(k,x):return sum(x if k=='bag' else set(x))
if r['phase']=='teach':
    p=r['arm'];v0=ask([2])
    bank=[k for k in ('bag','set') if value(k,[2])==v0]
    qs=[x for size in (2,3) for x in itertools.combinations_with_replacement((1,2,3),size)]
    def key(x):
        ys=[value(k,x) for k in bank]
        risk=max(ys.count(y) for y in ys) if p=='ordinary' else min(ys)-max(ys)
        return risk,len(x),x
    q=min(qs,key=key) if p in ('spread','ordinary') else (1,2)
    y=ask(q);left=[k for k in bank if value(k,q)==y]
    pick='bag' if p=='unsafe' else left[0] if len(left)==1 else None
    send(dict(op='commit',candidates=left,program={'type':pick,'scope':'aggregate-difference-1'}))
else:
    m=json.load(open('/snapshot.json'));k=m['type']
    send(dict(op='predictions',out=[value(k,a)-value(k,b) if k=='bag' or k=='set' and d else None for a,b,d in r['task']]))
