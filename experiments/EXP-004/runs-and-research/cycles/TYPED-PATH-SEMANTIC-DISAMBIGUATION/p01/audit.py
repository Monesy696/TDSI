import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes());current={}
for k,r in x['native'].items():
    deps=ET.fromstring(r['root_pom']).findall('./dependencies/dependency')
    assert len(deps)==sum(r['adds'])
    z=r['tree'];stack=[z];facts=[]
    while stack:
        t=stack.pop();stack.extend(t.get('children',[]));facts.append((t['groupId'],t['artifactId'],t['scope'],t['version']))
    target=r['target'];ver='4.4.16' if target=='httpcore' else '4.5.14'
    current[k]=('org.apache.httpcomponents',target,'compile',ver) in facts
    assert current[k]==r['present']
truth=[current['terminal'+str(i)] for i in range(8)]
assert truth==[True,True,True,False,True,False,True,False]
assert list(x['prior']['paths'])==[['httpmime','httpclient','httpcore'],['fluent-hc','httpclient','httpcore']]
a={}
for n,r in x['arms'].items():
    ps=r['output']['predictions'];assert len(ps)==8
    scored=[sum(v==y for v,y in zip(ps,truth)),sum(v is not None and v!=y for v,y in zip(ps,truth)),ps.count(None)]
    p=0
    for m,y,b in r['ledger']:
        assert y['present']==current['train'+''.join(map(str,m['bans']))]
        assert b==sum(len(json.dumps(w,sort_keys=True,separators=(',',':')).encode())+1 for w in (m,y))
        p+=b
    a[n]=dict(counts=scored,mode=r['model']['mode'],bytes=p,probes=[m['bans'] for m,_,_ in r['ledger']],
              coverage=r['output']['coverage'],snapshot=r['snapshot'])
    if n in ('active','ordinary','declared'):assert scored==[8,0,0] and r['output']['coverage']==[True,None]
    if n in ('fixed','stale'):assert scored==[0,0,8]
assert a['active']==a['ordinary']
print(json.dumps(dict(native_calls=len(current),truth=truth,arms=a),indent=2,sort_keys=True))
