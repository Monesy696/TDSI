import itertools,json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(name):
    send(dict(op='observe',name=name));return json.loads(input())
p=r['phase']
if p=='old':
    x=ask('alert')['body']; m={'old':[x[k]['level'] for k in ('fatality','economic')],'policy':None,'compiled':{}}
elif p=='buy':
    m=json.load(open('/snapshot.json'));mode=r['arm'];v=r['p4'];w=r['cost']
    # Expected whole-contract value scaled by 4; only two mutually exclusive feasible opening actions.
    gains={'pager':8,'contour':4+3*v}
    if mode=='wait':
        dec='contour'
    elif mode=='exact':
        branches=[('pager',8),('contour',sum(4 if z<v else 1 for z in range(4)))]
        dec=max(branches,key=lambda z:z[1])[0]
    elif mode=='density':
        dec=max(gains,key=lambda z:gains[z]/w[z])
    else:
        dec=max(gains,key=gains.get)
    m['policy']=dec
    if dec=='pager':
        x=ask('pager')
        if x['scope']==r['scope']:
            v=x['body']
            m['compiled']={z:{t['country_code']:max(range(len(t['rates'])),key=lambda i:t['rates'][i]) for t in v[a][b]}
                           for z,a,b in [('f','empirical_fatality','country_fatalities'),('d','empirical_economic','country_dollars')]}
elif p=='late':
    m=json.load(open('/snapshot.json'))
    if m['policy']=='contour':
        x=ask('contour');d={}
        if x['scope']==r['scope']:
            for f in x['body']['features']:
                k=str(float(f['properties']['value']));paths=f['geometry']['coordinates']
                assert f['geometry']['type']=='MultiLineString'
                d[k]=[len(paths),sum(map(len,paths)),min(v[0] for path in paths for v in path),max(v[1] for path in paths for v in path)]
            a=['lines','vertices','minLon','maxLat'] if r['activated'] else ['lines']
            m['compiled']={name:{k:s[i] for k,s in d.items()} for i,name in enumerate(a)}
else:
    m=json.load(open('/snapshot.json'))
    send(dict(op='result',old=m['old'],responses={name:[m['compiled'].get(name,{}).get(k) for k in keys] for name,keys in r['requests'].items()}))
    raise SystemExit
send(dict(op='model',state=m))
