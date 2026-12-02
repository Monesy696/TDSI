import json,sys,hashlib
from collections import Counter
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes());src=Path(sys.argv[2]);out={}
for ev,d in r.items():
    v={n:(src/(ev+'-'+n+'.json')).read_bytes() for n in ('pager','contour','alert')}
    p,c,a=[json.loads(v[k]) for k in ('pager','contour','alert')]
    f={};f['f']=dict((r['country_code'],r['rates'].index(max(r['rates']))) for r in p['empirical_fatality']['country_fatalities'])
    f['d']=dict((r['country_code'],r['rates'].index(max(r['rates']))) for r in p['empirical_economic']['country_dollars'])
    for k in ('lines','vertices','minLon','maxLat'):f[k]={}
    for x in c['features']:
        lev=str(float(x['properties']['value']));paths=x['geometry']['coordinates']
        points=[y for path in paths for y in path];f['lines'][lev]=len(paths)
        f['vertices'][lev]=len(points)
        f['minLon'][lev]=sorted(y[0] for y in points)[0];f['maxLat'][lev]=sorted(y[1] for y in points)[-1]
    assert d['old']['old']==[a[k]['level'] for k in ('fatality','economic')]
    expected_paths=dict(pager=['f','d'],contour=['lines','vertices','minLon','maxLat'])
    s={}
    for row in d['cases']:
        o=row['answers'];assert o['old']==d['old']['old']
        stale=row['stale'];tag=(str(row['p4']),row['arm']+('-control' if stale else ''))
        allowed=[] if stale else expected_paths[row['choice']][:(4 if row['slot']<row['p4'] else 1) if row['choice']=='contour' else 2]
        assert len(row['ledger'])==1 and row['raw']<=d['discretionary_limit']
        assert set(o['responses'])==set(f)
        for k,x in o['responses'].items():
            expx=[f[k].get(z) if k in allowed else None for z in d['requests'][k]];assert x==expx
        m,=row['ledger']
        assert row['raw']==m['n']==len(v[row['choice']]) and m['sha']==hashlib.sha256(v[row['choice']]).hexdigest()
        quote=lambda x:len(json.dumps(x,sort_keys=True,separators=(',',':')).encode())+1
        assert m['wire']==row['wire']==quote(m['req'])+quote(dict(scope=m['scope'],body=json.loads(v[row['choice']])))
        k='/'.join(tag);z=s.setdefault(k,dict(value=0,raw=0,wire=0,paths={},runs=0))
        z['value']+=len(allowed);z['raw']+=row['raw'];z['wire']+=row['wire'];z['runs']+=1
        label=row['choice'];z['paths'][label]=1+z['paths'].get(label,0)
    assert s['1/typed']['value']==s['1/exact']['value']==8
    assert s['3/typed']['value']==s['3/exact']['value']==13
    assert s['3/density']['value']==8 and s['3/typed-control']['value']==0
    assert s['1/wait']['value']==7
    out[ev]=dict(arms=s,limit=d['discretionary_limit'],old_cost=d['old_cost'])
print(json.dumps(out,indent=2,sort_keys=True))
