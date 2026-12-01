import json
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(op,w):
    send(dict(op=op,word=w));return json.loads(input())
x=json.loads(input());arm=x['arm']
with open('/snapshot.json') as f:s=json.load(f)
T=s['table'];edges=dict(s['edges'])
pairs=sorted(edges)
base=pairs[0][0];a,d=(t[1] for t in pairs);B=x['blockers']
assert pairs[1][0]==base and all(len(w)==2 for w in pairs)
def infer_order(c):
    p=ask('nfd',a+c);q=ask('nfd',c+a)
    if any(r['epoch']!=s['epoch'] for r in (p,q)):return None
    v,w=p['value'],q['value']
    if (v,w)==(a+c,c+a):return 0
    if v==w==a+c:return 1
    if v==w==c+a:return -1
    return None
def program(z,p,r,kind):
    if len(z)==1:return T['k1'].get(z)
    if z in edges:return edges[z]
    if len(z)!=3 or z[0]!=base or kind is None:return None
    left,right=z[1:]
    if left in B and base+right in edges:f,t=left,right
    elif right in B and base+left in edges:f,t=right,left
    else:return None
    if f not in p or r.get(f) is None or r.get(t) is None or (t!=a and r[t]!=0):return None
    if arm=='ordinary':
        earlier=(r[f],z.index(f))<(r[t],z.index(t))
    else:
        earlier=sorted((left,right),key=r.__getitem__)[0]==f
    block=earlier and (kind=='all' or kind=='relative' and r[f]>=r[t])
    if block:return base+f+t
    return edges[base+t]+f
if x['phase']=='fit':
    order={a:0}
    for c in [d]+B:order[c]=infer_order(c)
    stable=[]
    for c in B:
        p=ask('nfc',base+c)
        if p['value']==base+c and p['epoch']==s['epoch']:stable.append(c)
    options=['none','all','relative'];pilot=[]
    if arm!='nopilot' and len(stable)==2 and {order[c] for c in stable}=={0,-1}:
        words=[base+z+a for z in stable]
        profiles={j:tuple(program(w,stable,order,j) for w in words) for j in options}
        if len(set(profiles.values()))==len(options):
            for w in words:
                val=ask('nfc',w)
                pilot.append(val['value'] if val['epoch']==s['epoch'] else None)
            options=[j for j in options if profiles[j]==tuple(pilot)]
    kind=options[0] if len(options)==1 else None
    if arm=='never':kind='none'
    if arm=='always':kind='all'
    send(dict(op='state',model=dict(rank=order,stable=stable,fit_options=options,program=kind,epoch=s['epoch'])))
else:
    m=s['model'];out=[]
    for z in x['cases']:
        fields=z['fields']
        if z['kind']=='old':
            try:
                c=[edges[w] if w in edges else T['k1'][w] for w in fields]
                f=lambda v:''.join(T['k2'][x] for x in v)
                left=[T['k3'][edges.get(f(w),f(w))] for w in fields]
                right=[f(T['k3'][w]) for w in c]
                a1,b1='|'.join(left),'|'.join(right)
                out.append(['|'.join(c),a1,b1,a1!=b1])
            except KeyError:out.append(None)
        else:
            vals=[program(w,m['stable'],m['rank'],m['program']) for w in fields]
            out.append(None if None in vals else '|'.join(vals))
    send(dict(op='terminal',out=out))
