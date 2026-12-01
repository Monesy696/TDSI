import json,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes())
assert x['training'][0]['reply']['early']==x['training'][1]['reply']['early']
assert [q['reply']['id'] for q in x['training']]==[1,2]
e=lambda z:len(json.dumps(z,sort_keys=True,separators=(',',':')).encode())+1
s={}
for a,y in x['arms'].items():
    u={}
    for k,r in y.items():
        assert r['early']==[70] and not r['integrity']
        key='heldout-'+k;cl,co=r['final'];d={j:i for i,j in cl}
        assert d['previous']==70 and (d.get('intervening')==71)==(k=='shift')
        assert all(d[j]==i for i,j in co) and co==r['joined']
        if k=='noop':
            assert d[key]==71 and not co and r['state_change']=='commit';correct='correct-noop'
        elif k=='stale' and a!='sql_bound':
            assert key not in d and not co and r['state_change']=='refused';correct='stale-refusal'
        elif k=='shift' and a=='fixed':
            assert key not in d and not co and r['state_change']=='integrity-rejected';correct='failed-task-rolled-back'
        else:
            assert co==[[72 if k=='shift' else 71,key]] and r['state_change']=='commit';correct='committed-exact'
        assert r['writer_action']==(k in ('shift','noop'))
        wire=0
        for y0 in r['log']:
            n=e(y0['request'])+(0 if y0['reply'] is None else e(y0['reply']));assert n==y0['wire'];wire+=n
        u[k]=dict(result=correct,successful_sql=len(r['actor']),wire=wire,
                  captured_actor_return=r['returned'],loaded_oid=d.get(key),writer_action=r['writer_action'])
    s[a]=u
assert s['typed']==s['ordinary']
print(json.dumps(dict(arms=s,calibration_wire=sum(z['wire'] for z in x['training'])),sort_keys=True,indent=2))
