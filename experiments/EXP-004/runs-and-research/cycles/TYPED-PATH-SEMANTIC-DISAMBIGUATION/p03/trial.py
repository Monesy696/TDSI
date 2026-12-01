import base64,hashlib,json,lzma,os,re,shutil,subprocess,sys,zipfile
from pathlib import Path
P=Path(__file__).resolve().parent
PRIOR='77cdf585df65fb672a768bd10674aea10755d791c3cc07f6ff3fad74a586f87f'
MVN='bcfe4fe305c962ace56ac7b5fc7a08b87d5abd8b7e89027ab251069faebee516b0ded8961445d6d91ec1985dfe30f8153268843c89aa392733d1a3ec956c9978'
ECJ='29f6d3918ee02db4400c103bc25dd90a22491c3a395867d9393070cb96a7dd29'
def h(b):return hashlib.sha256(b).hexdigest()
def e(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def run(src,work):
    assert hashlib.sha512((src/'maven.tgz').read_bytes()).hexdigest()==MVN and h((src/'ecj.jar').read_bytes())==ECJ
    checks={}
    for man in (P.parent/'p01/offline.manifest',P/'cli-assets.manifest'):
        for line in man.read_text().splitlines():
            s,n=line.split('  ');assert h((src/n).read_bytes())==s
            checks[n]=s
    r=work/'local';shutil.copytree(src/'offline',r)
    mvn=src/'apache-maven-3.9.11';version=subprocess.check_output([str(mvn/'bin/mvn'),'-v'],text=True)
    assert '3e54c93a704957b63ee3494413a2b544fd3d825b' in version and '21.0.13.1' in version
    libs=':'.join(map(str,sorted((mvn/'lib').glob('*.jar'))))
    classes=work/'build';classes.mkdir()
    subprocess.run(['java','-Xmx384m','-jar',str(src/'ecj.jar'),'-17','-nowarn','-cp',libs,'-d',str(classes),str(P/'ReportMojo.java')],check=True,timeout=30)
    locale=r/'org/tdsi/artifact-report/1';locale.mkdir(parents=True)
    (locale/'artifact-report-1.pom').write_text('<project><modelVersion>4.0.0</modelVersion><groupId>org.tdsi</groupId><artifactId>artifact-report</artifactId><version>1</version><packaging>maven-plugin</packaging></project>')
    with zipfile.ZipFile(locale/'artifact-report-1.jar','w') as z:
        n='org/tdsi/mojo/ReportMojo.class'
        z.writestr(zipfile.ZipInfo(n),(classes/n).read_bytes())
        z.writestr(zipfile.ZipInfo('META-INF/maven/plugin.xml'),(P/'plugin.xml').read_bytes())
    settings=work/'settings.xml';settings.write_text('<settings/>')
    raw=lzma.decompress(base64.b64decode((P.parent/'p02/results/primary.json.xz.b64').read_bytes()));assert h(raw)==PRIOR
    rows=[]
    for row in json.loads(raw)['rows']:
        case,order=row['case'],row['order']
        if case>=4 and order=='reverse':continue
        f=work/(str(case)+'-'+order);f.mkdir()
        p=f/'pom.xml';p.write_text(row['pom'])
        env={**os.environ,'MAVEN_OPTS':'-Xmx384m'}
        for k in ('MAVEN_ARGS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS'):env.pop(k,None)
        args=[str(mvn/'bin/mvn'),'-B','-ntp','-o','-s',str(settings),'-gs',str(settings),'-Dmaven.repo.local='+str(r),
              '-f',str(p),'org.tdsi:artifact-report:1:print']
        o=subprocess.run(args,cwd=f,text=True,capture_output=True,timeout=20,env=env)
        log=o.stdout+o.stderr;(f/'cli.log').write_text(log)
        assert o.returncode==0 and 'BUILD SUCCESS' in log,str(f/'cli.log')
        coords=sorted(re.findall(r'^TDSI_COORD\|[^\r\n]+',log,re.M))
        assert coords
        for line in coords:
            _,group,a,ext,sc,v,check=line.split('|')
            loc='offline/'+group.replace('.','/')+'/'+a+'/'+v+'/'+a+'-'+v+'.'+ext
            assert check==checks[loc] and sc=='compile'
        rows.append(dict(id=case,order=order,pom_sha=h(p.read_bytes()),coords=coords,prior=row['present']))
    return dict(asset_sizes={n:(src/n).stat().st_size for n in checks},rows=rows,mojo_jar_sha=h((locale/'artifact-report-1.jar').read_bytes()),prior=PRIOR)
if __name__=='__main__':
    new=Path(sys.argv[2]).resolve();new.mkdir()
    print(e(run(Path(sys.argv[1]).resolve(),new)).decode())
