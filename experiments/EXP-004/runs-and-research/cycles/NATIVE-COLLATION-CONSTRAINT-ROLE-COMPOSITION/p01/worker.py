import json,itertools
def emit(o):print(json.dumps(o,sort_keys=True,separators=(',',':')),flush=True)
a=json.loads(input());t=a['tables'];roles=('P','C','AND','OR')
def e(i,x,y):
    def key(rule,s):
        cut,j,k=rule;return ''.join(t[j if len(c.encode())<=cut else k][c] for c in s)
    ans={key(h,x)==key(h,y) for h in a['eq'][str(i)]}
    return next(iter(ans)) if len(ans)==1 else None
def owner(h,p,c,x,y):
    ep,ec=e(p,x,y),e(c,x,y)
    if None in (ep,ec):return None
    return {'P':ep,'C':ec,'OR':ep or ec,'AND':ep and ec}[h]
def supported(s):return isinstance(s,str) and 0<len(s)<=12 and set(s)<=set(t[0])
def lower(c):return chr(ord(c)+32) if 'A'<=c<='Z' else c
def src(i,x,y):return x==y if i==0 else ''.join(map(lower,x))==''.join(map(lower,y))
def calc(case,h):
    op,en,p,c,x,y=case
    if not en or not supported(x) or not supported(y):return None
    z=(lambda pp,cc,xx,yy:src(pp,xx,yy)) if a['policy']=='source' else (lambda pp,cc,xx,yy:owner(h,pp,cc,xx,yy))
    eq=z(p,c,x,y)
    if op=='insert':return eq
    if eq is None:return None
    child=x if eq else y;grand=x
    if a['policy']=='bytes':child=y
    if child!=x:
        eq2=z(c,0,x,child)
        if eq2 is None:return None
        if not eq2 or a['policy']=='bytes':grand=child
    return [y,child,grand]
if a['phase']=='fit':
    pool=[(p,c,x,y) for p,c in ((0,0),(1,1),(0,1),(1,0)) for x,y in itertools.combinations(a['dev'],2)
          if e(0,x,y)!=e(1,x,y)]
    hs=list(roles); steps=[]
    for _ in range(2):
        if not pool:break
        def parts(v):
            k=sum(owner(h,*v) for h in hs)
            return k,len(hs)-k
        if a['policy']=='fixed':v=pool[0]
        elif a['policy']=='ordinary':v=min(pool,key=lambda v:max(parts(v)))
        else:v=max(pool,key=lambda v:parts(v)[0]*parts(v)[1])
        if a['policy']!='fixed' and not all(parts(v)):break
        # Fixed arm reserves a second identical-role design (not duplicated same schema).
        if a['policy']=='fixed':pool=[q for q in pool if q[:2]!=v[:2]]
        else:pool.remove(v)
        emit(dict(op='buy',case=v));ans=json.loads(input())['committed']
        hs=[h for h in hs if owner(h,*v)==ans];steps.append([v,ans,hs])
    emit(dict(op='state',roles=hs,trace=steps))
else:
    with open('/snapshot.json') as f:s=json.load(f)
    out=[]
    for case in a['cases']:
        vals={json.dumps(calc(case,h),ensure_ascii=True) for h in s['roles']}
        out.append(json.loads(next(iter(vals))) if len(vals)==1 else None)
    emit(dict(op='pred',values=out))
