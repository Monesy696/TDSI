import itertools,json
r=json.loads(input());mode=r['mode'];p=r['phase']
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def obs(k):
    send(dict(op='observe',key=k));return json.loads(input())
def value(s,y):return int('E'in s)+2*int('P'in s)+int('M'in s)+(1+3*(y=='B'))*int('G'in s)+3*(y=='A' and 'E'in s and 'M'in s)
def estimate(s,y):
    return 4*value(s,y) if y else r['p4']*value(s,'A')+(4-r['p4'])*value(s,'B')
def price(s):return sum(r['cost'][k] for k in s)
def options(pre):
    ns=['G','M','P']
    if mode=='ordinary':
        trial=[t for n in range(4) for t in itertools.combinations(ns,n)]
    else:trial=[tuple(n for i,n in enumerate(ns) if b>>i&1) for b in range(8)]
    return [pre+t for t in trial if len(pre+t)<=2 and price(pre+t)<=r['cap']]
def pick(pre,y):return min(options(pre),key=lambda s:(-estimate(s,y),price(s),s))
m=json.load(open('/snapshot.json'))
def read(k):
    q=obs(k)
    if q['epoch']!=r['event']:return
    z=q['body']
    if k=='P':m['data'][k]=z['empirical_economic']['total_dollars']
    elif k=='E':
        w=z['population_exposure'];m['data'][k]={str(n):v for n,v in zip(w['mmi'],w['aggregated_exposure'])}
    else:
        cnt={}
        for f in z['features']:
            u=f['properties'];f0=f['geometry'];assert f0['type']=='MultiLineString' and u['units']==('mmi' if k=='M' else 'pctg')
            key=str(int(u['value'])) if k=='M' and int(u['value'])==u['value'] else str(float(u['value']))
            cnt[key]=len(f0['coordinates'])
        m['data'][k]=cnt
if p=='early':
    a=min([(),('E',)],key=lambda s:(-sum(value(pick(s,y),y)*w for y,w in [('A',r['p4']),('B',4-r['p4'])]),price(s),s))
    m['early']=list(a)
    for k in a:read(k)
elif p=='late':
    pre=tuple(m['early']);m['chosen']=list(pick(pre,r['signal']))
    for k in m['chosen'][len(pre):]:read(k)
else:
    z=m['data'];d={k:([z.get(k,{}).get(i) for i in ks] if k!='P' else z.get(k)) for k,ks in r['tasks'].items()}
    d['joint']=[None if not 'E'in z or not 'M'in z or r['signal']!='A' or k not in z['E'] or k not in z['M'] else [z['E'][k],z['M'][k]] for k in r['tasks']['M']]
    send(dict(op='result',old=m['old'],data=d,acquired=sorted(z)));raise SystemExit
send(dict(op='model',state=m))
