import json,sys,xml.etree.ElementTree as ET,hashlib
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes());assert len(x['rows'])==16
pairs=[];flips=[]
def inspect(row):
    p=row['pom'];assert hashlib.sha256(p.encode()).hexdigest()==row['root_sha']
    xml=ET.fromstring(p);top=xml.find('dependencies');heads=list(top)
    names=[z.findtext('artifactId') for z in heads]
    meta={z.findtext('artifactId'):ET.tostring(z) for z in heads}
    xml.remove(top);other=ET.tostring(xml)
    track={};roots=[];parent=[]
    for s in row['tree']:
        _,d,g,a,t,c,v=s.split('|');d=int(d)
        parent=parent[:d]+[a]
        if d==1:roots.append(a)
        if g=='org.apache.httpcomponents' and (a,v) in (('httpcore','4.4.16'),('httpclient','4.5.14')):
            assert t=='jar' and c=='compile'
            track.setdefault(a,[]).append(parent[1:])
    assert roots==names and row['present']==bool(track.get('httpcore'))
    assert len(track.get('httpclient',[]))<=1
    return names,meta,other,track
for i in range(8):
    a,b=x['rows'][2*i:2*i+2]
    assert a['case']==b['case']==i and [a['order'],b['order']]==['forward','reverse']
    left,meta1,xml1,g1=inspect(a);right,meta2,xml2,g2=inspect(b)
    assert left==right[::-1] and meta1==meta2 and xml1==xml2
    assert a['present']==a['expected_p01']
    y=[a['present'],b['present']]
    if y[0]!=y[1]:flips.append(i)
    pairs.append(dict(case=i,adds=a['adds'],bans=a['bans'],orders=[left,right],result=y,retained_httpclient=[g1.get('httpclient'),g2.get('httpclient')]))
assert flips==[1,2]
assert [r['result'] for r in pairs]==[[True,True],[True,False],[False,True],[False,False],
                                      [True,True],[False,False],[True,True],[False,False]]
print(json.dumps(dict(pairs=pairs,flips=flips,native_cases=16),sort_keys=True,indent=2))
