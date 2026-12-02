import hashlib,json,sys,tempfile,types
from pathlib import Path
from lxml import etree as E
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
X='http://www.w3.org/1999/XSL/Transform'
S=['first','other'];TOK={'first':['r1','m2','s3'],'other':['d4','h5','p6']}
MENU=['AB','BC','ABC'];MODES=['indexed','ordinary','global','root-only','bad-proof']
EPOCHS=['same','change']
def b(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def wrap(x):return f'<xsl:stylesheet version="1.0" xmlns:xsl="{X}">'+x+'</xsl:stylesheet>'
def template(k,s,pri):return f'<xsl:template match="record[@{k}]" priority="{pri}">{s}|<xsl:value-of select="@p"/></xsl:template>'
def doc(name,z):
    a,j,c=TOK[name]; kind='include' if z==1 else 'import'
    return {'main.xsl':wrap('<xsl:include href="bridge.xsl"/><xsl:output method="text"/>'),
            'bridge.xsl':wrap(f'<xsl:{kind} href="tail.xsl"/>'+template('B',j,2)+'<xsl:include href="third.xsl"/>'),
            'tail.xsl':wrap(template('A',a,3)),
            'third.xsl':wrap(template('C',c,4 if z==2 else 1))}
class Resolve(E.Resolver):
    def __init__(self,d):self.d=d
    def resolve(self,url,pub,ctx):
        base='file:///f/'
        if not url.startswith(base) or url[len(base):] not in self.d:raise ValueError('unexpected resolver reference')
        return self.resolve_string(self.d[url[len(base):]],ctx,base_url=url)
def engine(st):
    p=E.XMLParser(no_network=True,resolve_entities=False);p.resolvers.add(Resolve(st))
    return E.XSLT(E.fromstring(st['main.xsl'].encode(),p,base_url='file:///f/main.xsl'),access_control=E.XSLTAccessControl.DENY_ALL)
def run(Ef,q,p):
    root=E.Element('record',p=p)
    for a in q:root.set(a,'1')
    return str(Ef(root))
def manifest(files):
    return {s:{'whole':sha(b(d)),'root':sha(d['main.xsl'].encode())} for s,d in files.items()}
def experiment(iso):
    fixtures={'same':{s:doc(s,0) for s in S},'change':{s:doc(s,int(s=='other')) for s in S}}
    fitted={(e,n):engine(f) for e,sc in fixtures.items() for n,f in sc.items()}
    ms={e:manifest(f) for e,f in fixtures.items()}
    oracle=lambda e,n,q,p:run(fitted[e,n],q,p)
    def stage(phase,snapshot=None,mode=None,test=None,cases=None):
        x=dict(phase=phase,scopes=S,mounted=snapshot is not None,mode=mode)
        if phase in ('fit','assess','renew'):
            x.update(manifest=ms[test],valid=mode!='bad-proof' or phase=='fit',menu=MENU)
        if cases is not None:x['cases']=cases
        cap={'old':6,'fit':2,'renew':1}.get(phase,0)
        paid=[];trace=[];end=[]
        snap=iso.HERE/'state.json'
        if snapshot is not None:snap.write_bytes(b(snapshot))
        def handle(q):
            assert not end
            if q['op']!='read':end.append(q);return
            s=q['scope'];matches=q['match'];k=len(paid)
            assert s in S
            if phase=='old':assert len(matches)==1
            else:assert matches in MENU
            assert phase in ('fit','renew','old')
            if k>=cap or (phase=='fit' and any(v['scope']==s for v in paid)):reply={'ok':False}
            else:
                payload=f'{phase}-{k}';val=oracle(test or 'same',s,matches,payload)
                reply=dict(ok=True,payload=payload,value=val);paid.append(q)
            trace.append([q,reply,len(b(q))+len(b(reply))+2])
            return reply
        iso.child(x,handle,snap if snapshot is not None else None)
        assert len(end)==1
        return dict(input=x,output=end[0],trace=trace,paid=len(paid),wire=len(b(x))+len(b(end[0]))+2+sum(r[2] for r in trace))
    def inp(kind,targets):return [(s,q,f'{kind}-{i}-{s}') for s in S for i,q in enumerate(targets)]
    teach=stage('old');old=teach['output']['state'];qual=inp('qual','ABC')
    oldtest=stage('call',old,cases=qual)
    otrue=[oracle('same',n,q,p) for n,q,p in qual]
    assert oldtest['output']['values']==otrue
    terminal=inp('fresh',['A','B','C','AB','AC','BC','ABC'])
    arms={}
    for mode in MODES:
        initial=stage('fit',old,mode,'same')
        s0=initial['output']['state'];init_eval=stage('call',s0,cases=terminal)
        alts={}
        for e in EPOCHS:
            pre=stage('assess',s0,mode,e);prescore=stage('call',pre['output']['state'],cases=terminal)
            update=stage('renew',s0,mode,e);postscore=stage('call',update['output']['state'],cases=terminal)
            phases=[teach,oldtest,initial,init_eval,pre,prescore,update,postscore]
            wire=sum(r['wire'] for r in phases)
            assert sum(r['paid'] for r in phases)<=9 and wire<=8192
            assert len(b(update['output']['state']))<=2048
            alts[e]=dict(pre=pre,prescore=prescore,renew=update,postscore=postscore,wire=wire)
        arms[mode]=dict(initial=initial,init_eval=init_eval,variants=alts)
    return dict(engines=[E.LXML_VERSION,E.LIBXSLT_VERSION],fixtures=fixtures,teach=teach,oldtest=oldtest,old_truth=otrue,
                results=arms,truth={k:[oracle(k,n,q,p) for n,q,p in terminal] for k in EPOCHS},
                alternative_triples={name:[run(engine(doc(name,i)),'ABC','alt') for i in range(3)] for name in S},
                cases=terminal)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('xgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(b(experiment(iso)).decode())
