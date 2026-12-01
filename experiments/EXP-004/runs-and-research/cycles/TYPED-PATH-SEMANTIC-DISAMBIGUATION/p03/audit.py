import base64,hashlib,json,lzma,sys
from pathlib import Path
p=Path(__file__).resolve().parent
x=json.loads(Path(sys.argv[1]).read_bytes());r=lzma.decompress(base64.b64decode((p.parent/'p02/results/primary.json.xz.b64').read_bytes()))
assert x['prior']==hashlib.sha256(r).hexdigest()
prev={(z['case'],z['order']):z for z in json.loads(r)['rows']};sha={}
for line in (p/'cli-assets.manifest').read_text().splitlines():
    s,n=line.split('  ');sha[n]=s
found={}
for item in x['rows']:
    ident=(item['id'],item['order']);ro=prev[ident]
    assert item['pom_sha']==ro['root_sha'] and item['prior']==ro['present']
    table={}
    for k in item['coords']:
        _,g,a,t,c,v,s=k.split('|')
        n='offline/'+g.replace('.','/')+'/'+a+'/'+v+'/'+a+'-'+v+'.'+t
        assert c=='compile' and s==sha[n]
        table[g,a,v]=s
    key=('org.apache.httpcomponents','httpcore','4.4.16')
    found[ident]=key in table
    assert found[ident]==ro['present']
assert set(found)=={(i,j) for i in range(8) for j in ('forward','reverse') if i<4 or j=='forward'}
print(json.dumps(dict(parity=len(found),found=[(i,j,v) for (i,j),v in sorted(found.items())],manifest_bytes=sum(x['asset_sizes'].values())),indent=2,sort_keys=True))
