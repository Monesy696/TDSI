import hashlib,json,os,subprocess,sys,tempfile,types,xml.etree.ElementTree as ET
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
PINS={'httpmime':'e0fec4ad7ff9259c02de86e333761c9a03df9a05b646397e3a325d1c34f8feb1','fluent-hc':'b6feb5f292afee0adbadf0b405964bc32fa73891d402abcbec621de37a503e2c','httpclient':'f18355af4cf80a8a4ef04ebd742a47e90a7eaf080c725b2095dbc4fc5dbdefb7',
      'httpcomponents-client':'5bad1de4f101447659f89d089868ccbad64a68cc503d2d65410b51f6904aa061','httpcore':'3cbad849b35dacfe6cec31adada2c623c026c3261141b0d26eec7e399c6cd7fa'}
NS={'p':'http://maven.apache.org/POM/4.0.0'}
BRANCHES=['httpmime','fluent-hc'];MENU=[[0,0],[0,1],[1,0],[1,1]]
TERMINAL=[[[1,1],b] for b in MENU]+[[[1,0],[0,0]],[[1,0],[1,0]],[[0,1],[0,0]],[[0,1],[0,1]]]
ARMS=('active','ordinary','fixed','stale','plain','veto','declared')
E='apache-httpcomponents-locked'
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def graph(src):
    ar={}
    for k,pin in PINS.items():
        b=(src/'release'/f'{k}.pom').read_bytes();assert h(b)==pin;kx=ET.fromstring(b)
        ds=kx.findall('p:dependencies/p:dependency',NS)
        pick=[x.findtext('p:artifactId',namespaces=NS) for x in ds
              if x.findtext('p:scope','compile',NS)=='compile' and x.findtext('p:type','jar',NS)=='jar']
        ar[k]=sorted(set(pick)&set(PINS))
        if k=='httpcomponents-client':
            q=[x for x in kx.findall('p:dependencyManagement/p:dependencies/p:dependency',NS) if x.findtext('p:artifactId',namespaces=NS)=='httpcore']
            assert len(q)==1
            ver=q[0].findtext('p:version',namespaces=NS)
            if ver.startswith('${'):ver=kx.findtext('p:properties/p:'+ver[2:-1],namespaces=NS)
            assert ver=='4.4.16'
    assert ar['httpmime']==ar['fluent-hc']==['httpclient'] and ar['httpclient']==['httpcore']
    return {k:v for k,v in ar.items() if k in BRANCHES+['httpclient']}
def native(src,folder,target,adds,bans,records,id):
    direct=[]
    for i,a in enumerate(BRANCHES):
        if adds[i]:
            ex='<exclusions><exclusion><groupId>org.apache.httpcomponents</groupId><artifactId>'+target+'</artifactId></exclusion></exclusions>' if bans[i] else ''
            direct.append('<dependency><groupId>org.apache.httpcomponents</groupId><artifactId>'+a+'</artifactId><version>4.5.14</version>'+ex+'</dependency>')
    xml='<project><modelVersion>4.0.0</modelVersion><groupId>org.tdsi</groupId><artifactId>'+id+'</artifactId><version>1</version><dependencies>'+''.join(direct)+'</dependencies></project>\n'
    where=folder/id;where.mkdir()
    f=where/'pom.xml';f.write_text(xml)
    b=where/'tree.json';log=where/'maven.log'
    cmd=[str(src/'apache-maven-3.9.11/bin/mvn'),'-B','-ntp','-Dmaven.repo.local='+str(src/'local'),
         '-f',str(f),'org.apache.maven.plugins:maven-dependency-plugin:3.9.0:tree','-DoutputType=json','-DoutputFile='+str(b)]
    with log.open('wb') as lh:
        rc=subprocess.run(cmd,timeout=75,stdout=lh,stderr=subprocess.STDOUT,env={**os.environ,'MAVEN_OPTS':'-Xmx384m'}).returncode
    assert rc==0 and b.is_file(),str(log)
    tree=json.loads(b.read_text())
    got=set()
    def rec(t):
        if t['groupId']=='org.apache.httpcomponents' and t['type']=='jar' and t['scope']=='compile':
            got.add((t['artifactId'],t['version']))
        for c in t.get('children',[]):rec(c)
    rec(tree)
    ver='4.5.14' if target=='httpclient' else '4.4.16'
    records[id]=dict(target=target,adds=adds,bans=bans,root_pom=xml,tree=tree,present=(target,ver) in got)
    return records[id]['present']
def experiment(iso,src,folder,previous=None):
    g=graph(src);raw={} if previous is None else previous
    def ask(target,adds,bans,id):
        if previous is not None:
            z=previous[id];assert (target,adds,bans)==(z['target'],z['adds'],z['bans']);return z['present']
        assert len(raw)<12
        return native(src,folder,target,adds,bans,raw,id)
    tmp=iso.HERE/'state';state=[]
    inp=dict(phase='fit',g=g,branches=BRANCHES,goal='httpcore',epoch=E)
    iso.child(inp,lambda x:state.append(x));assert len(state)==1
    old=state[0]['model'];res={}
    teach={}
    for a in ARMS:
        rec=[];ledger=[]
        def fit(m):
            if m['op']=='commit':rec.append(m);return
            z=m['bans'];assert len(ledger)<2 and z in MENU and not rec
            id='train'+''.join(map(str,z))
            if id not in teach:teach[id]=ask('httpclient',[1,1],z,id)
            y=dict(epoch='obsolete' if a=='stale' else E,present=teach[id])
            b=len(e(m))+len(e(y))+2;ledger.append([m,y,b]);assert sum(c for _,_,c in ledger)<=400
            return y
        tmp.write_bytes(e(old));iso.child(dict(phase='extend',arm=a,menu=MENU),fit,tmp)
        assert len(rec)==1
        s=rec[0]['model'];tmp.write_bytes(e(s));pred=[]
        iso.child(dict(phase='terminal',terminal=TERMINAL,coverage=[[True,None],[False,None]]),lambda m:pred.append(m),tmp)
        assert len(pred)==1
        res[a]=dict(model=s,ledger=ledger,output=pred[0],snapshot=len(e(s)))
    # No learner is running after this point, nor can it read these terminal trees.
    for i,(adds,bans) in enumerate(TERMINAL):ask('httpcore',adds,bans,'terminal'+str(i))
    return dict(graph=g,prior=old,arms=res,native=raw,prior_input_bytes=len(e(inp)))
if __name__=='__main__':
    src=Path(sys.argv[1]).resolve();folder=Path(sys.argv[2]).resolve();folder.mkdir()
    prior=json.loads(Path(sys.argv[3]).read_bytes())['native'] if len(sys.argv)>3 else None
    if prior is None:
        ver=subprocess.check_output([str(src/'apache-maven-3.9.11/bin/mvn'),'-v'],text=True)
        assert '3.9.11' in ver and '3e54c93a704957b63ee3494413a2b544fd3d825b' in ver
    sys.path.insert(0,str(G)); iso=types.ModuleType('mavengate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(experiment(iso,src,folder,prior)).decode())
