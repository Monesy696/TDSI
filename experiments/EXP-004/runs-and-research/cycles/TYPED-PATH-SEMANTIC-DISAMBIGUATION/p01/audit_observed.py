"""Secondary descriptive audit: never a replacement for the failed registered threshold."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes());targets={}
for tag,r in x['native'].items():
    a,b=r['adds'],r['bans'];target=r['target']
    doc=ET.fromstring(r['root_pom'])
    expected=[(z, bool(b[k])) for k,z in enumerate(['httpmime','fluent-hc']) if a[k]]
    actual=[(d.findtext('artifactId'),d.findtext('./exclusions/exclusion/artifactId')==target) for d in doc.findall('./dependencies/dependency')]
    assert actual==expected
    rows=[z.split('|') for z in r['resolver_rows']]
    version={'httpclient':'4.5.14','httpcore':'4.4.16'}[target]
    target_key=['org.apache.httpcomponents',target,'jar','compile',version]
    targets[tag]=any(z[2:]==target_key for z in rows)
    assert targets[tag]==r['present']
truth=[targets['terminal'+str(i)] for i in range(8)]
prereg=[True,True,True,False,True,False,True,False]
findings={}
for k,r in x['arms'].items():
    p=r['output']['predictions']; W=0
    assert len(p)==len(truth)
    for m,h,n in r['ledger']:
        assert h['present']==targets['train'+''.join(map(str,m['bans']))]
        w=sum(len(json.dumps(z,sort_keys=True,separators=(',',':')).encode())+1 for z in (m,h));assert w==n;W+=w
    findings[k]=dict(exact=sum(a==b for a,b in zip(p,truth)),wrong=sum(a is not None and a!=b for a,b in zip(p,truth)),refuse=p.count(None),wire=W)
print(json.dumps(dict(scientific_gate='held-original-prereg-assertion-failed',recorded_native=len(targets),
    preregistered_expectation=prereg,observed_graph_truth=truth,contradicted=[i for i,(a,b) in enumerate(zip(prereg,truth)) if a!=b],
    findings=findings,partial_coverage_rules='not-authorized-under-observed-mediation'),indent=2,sort_keys=True))
