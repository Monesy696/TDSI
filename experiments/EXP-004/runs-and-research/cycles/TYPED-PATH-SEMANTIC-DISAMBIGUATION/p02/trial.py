import base64,hashlib,json,lzma,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
P=Path(__file__).resolve().parent
OLD='0f82199c10c0507bdf5b1d9c1d677abfce35a7ecfa58f509c67a06935abb3cca'
MVN='bcfe4fe305c962ace56ac7b5fc7a08b87d5abd8b7e89027ab251069faebee516b0ded8961445d6d91ec1985dfe30f8153268843c89aa392733d1a3ec956c9978'
ECJ='29f6d3918ee02db4400c103bc25dd90a22491c3a395867d9393070cb96a7dd29'
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(x):return hashlib.sha256(x).hexdigest()
def run(src,out):
    pred=P.parent/'p01'
    z=lzma.decompress(base64.b64decode((pred/'results/primary.json.xz.b64').read_bytes()));assert h(z)==OLD
    prior=json.loads(z)['native']
    assert hashlib.sha512((src/'maven.tgz').read_bytes()).hexdigest()==MVN and h((src/'ecj.jar').read_bytes())==ECJ
    for s in (pred/'offline.manifest').read_text().splitlines():
        c,n=s.split('  ');assert h((src/n).read_bytes())==c
    mvn=src/'apache-maven-3.9.11';ver=subprocess.check_output([str(mvn/'bin/mvn'),'-v'],text=True)
    assert '3e54c93a704957b63ee3494413a2b544fd3d825b' in ver and '21.0.13.1' in ver
    libs=':'.join(map(str,sorted((mvn/'lib').glob('*.jar'))))
    classes=out/'classes';classes.mkdir()
    subprocess.run(['java','-Xmx384m','-jar',str(src/'ecj.jar'),'-17','-nowarn','-cp',libs,'-d',str(classes),str(pred/'Resolve.java')],check=True,timeout=30)
    rows=[]
    for i in range(8):
        case=prior['terminal'+str(i)]
        for order in ('forward','reverse'):
            case_dir=out/(str(i)+'-'+order);case_dir.mkdir();p=case_dir/'pom.xml'
            tree=ET.fromstring(case['root_pom']);deps=tree.find('dependencies')
            kids=list(deps)
            if order=='reverse':deps[:]=kids[::-1]
            content=ET.tostring(tree,encoding='unicode')
            p.write_text(content)
            source_cache=out/('local-'+order)
            argv=['java','-Xmx384m','-cp',str(classes)+':'+libs,'Resolve',str(p),str(src/'offline'),str(source_cache)]
            res=subprocess.run(argv,text=True,capture_output=True,timeout=15)
            (case_dir/'raw.log').write_text(res.stdout+res.stderr)
            assert res.returncode==0,str(case_dir)
            tree_rows=[s for s in res.stdout.splitlines() if s.startswith('row|')]
            assert tree_rows
            items=[s.split('|')[1:] for s in tree_rows]
            root=items[0];assert root[2]=='terminal'+str(i)
            got=any(z[1:]==['org.apache.httpcomponents','httpcore','jar','compile','4.4.16'] for z in items)
            rows.append(dict(case=i,order=order,pom=content,root_sha=h(content.encode()),present=got,tree=tree_rows,
                             expected_p01=case['present'],bans=case['bans'],adds=case['adds']))
    return dict(rows=rows,mvn='3.9.11',resolver='1.9.24',java='21.0.13.1',prior=OLD)
if __name__=='__main__':
    dst=Path(sys.argv[2]).resolve();dst.mkdir()
    print(e(run(Path(sys.argv[1]).resolve(),dst)).decode())
