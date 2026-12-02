import json,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes());scores={}
exp=[None,{'clock'},{'scanA','side','stats','bloom','dash','viz','rank','ledger'},{'prep'},{'clock','dash','viz'}]
cold={}
for p in r['stages']:
    i=p['stage'];gold=set(p['native'])
    if i:assert gold==exp[i]
    assert len(gold)==len(p['native'])
    for k,a in p['arms'].items():
        plan=a['plan'];n=set() if plan is None else set(plan)
        c=dict(extra=sorted(n-gold),missing=sorted(gold-n),refused=plan is None,
               exact_output=a['output']==p['hashes'],observations=len(a['ledger']),wire=0)
        for msg in a['ledger']:
            n=sum(len(json.dumps(msg[z],sort_keys=True,separators=(',',':')).encode())+1 for z in ('req','reply'))
            assert msg['wire']==n;c['wire']+=n
        if k in ('typed','ordinary_delta','refresh'):
            assert not c['extra'] and not c['missing'] and c['exact_output']
        if i==4 and k=='stale':assert c['refused']
        if i==4 and k=='blind-old':assert c['missing']==['dash','viz'] and not c['exact_output']
        if i in (1,3) and k=='flat':assert c['extra']
        scores.setdefault(k,[]).append(c)
assert all(len(x)==5 for x in scores.values())
assert scores['typed']==scores['ordinary_delta']
print(json.dumps(dict(scores=scores,trace=[p['native'] for p in r['stages']]),indent=2,sort_keys=True))
