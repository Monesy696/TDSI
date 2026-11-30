import hashlib,json,re,sys,tempfile,types,xml.etree.ElementTree as ET
from pathlib import Path
P=Path(__file__).resolve().parent
G=P.parents[2]/'W00/gate'
CAP=64
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
PIN=dict((path,dig) for dig,path in (row.split() for row in (P/'pins.sha256').read_text().splitlines()))
def read(source,ref):
    b=(source/ref).read_bytes();assert sha(b)==PIN[ref];return ET.fromstring(b)
def dataset(src,tag):
    loc=sorted(Path(p).stem for p in PIN if p.startswith(tag+'/') and not p.endswith('/supplementalData.xml'))
    p={}
    for n in read(src,f'{tag}/supplementalData.xml').findall('parentLocales/parentLocale'):
        if n.get('component'):continue
        for l in n.get('locales').split():
            if l in loc:
                assert l not in p;p[l]=n.get('parent')
    p={l:p.get(l,l.rsplit('_',1)[0] if '_' in l else 'root' if l!='root' else None) for l in loc}
    for l in loc:
        seen=set()
        while l is not None:
            assert l in p and l not in seen;seen.add(l);l=p[l]
    v={}
    for l in loc:
        z=read(src,f'{tag}/{l}.xml')
        assert z.tag=='ldml' and z.find('alias') is None and z.find('localeDisplayNames/alias') is None and z.find('localeDisplayNames/territories/alias') is None
        m={}
        for n in z.findall('localeDisplayNames/territories/territory'):
            k=n.get('type')
            if not re.fullmatch('[A-Z]{2}',k) or n.get('alt') is not None:continue
            assert not list(n) and n.text is not None and k not in m
            if n.text!='↑↑↑':m[k]=n.text
        v[l]=m
    return p,v
def direct(p,vs,l,k):
    trail=[]
    while l is not None:
        trail.append(l)
        if k in vs[l]:
            x=vs[l][k]
            return [None if x=='∅∅∅' else x,l],trail
        l=p[l]
    return [None,None],trail
def scores(out,truth):
    v=[a==b for a,b in zip(out,truth,strict=True)]
    return dict(exact=sum(v),wrong=sum(a is not None and not ok for a,ok in zip(out,v)),refuse=out.count(None))
def suite(iso,src):
    p,a=dataset(src,'44');p2,b=dataset(src,'46');assert p==p2
    keys=sorted(a['en']);cases=[(l,k) for l in p for k in keys]
    before=[direct(p,a,*q) for q in cases];after=[direct(p,b,*q) for q in cases]
    changes=[(l,k) for l,k in cases if a[l].get(k)!=b[l].get(k)]
    pivotal=[]
    for (l,k),(oo,ow),(nn,nw) in zip(cases,before,after,strict=True):
        w=nn[1];old=oo[1]
        if oo[0]!=nn[0] and w is not None and old is not None and w in ow[:-1] and k not in a[w] and nn[0] is not None and a[old].get(k)==b[old].get(k):
            pivotal.append(dict(query=[l,k],old=oo,current=nn,change=[w,k]))
    elig=dict(keys=len(keys),queries=len(cases),max_path=max(map(len,(w for _,w in before))),changed=changes,pivotal=pivotal,
         official_changes=sum(x[0]!=y[0] for x,y in zip(before,after)))
    if not pivotal:
        return dict(status='ineligible-no-pivotal-example',elig=elig,releases=['44','46'],rows=[])
    qmenu=changes[:CAP];stop=min(tuple(x['change']) for x in pivotal)
    assert stop in qmenu
    boot=dict(phase='learn',version='44',par=p,keys=keys,vals=a)
    snap=iso.HERE/'snapshot.json'; retained=None
    def boot_cb(x):
        nonlocal retained
        assert retained is None;retained=x['commit']
    iso.child(boot,boot_cb)
    assert retained is not None
    for (l,k),(value,trail) in zip(cases,before,strict=True):
        assert retained['proof'][l][k]==[value,trail]
    initial=enc(retained); rows=[]
    for arm,fault in [('reverse',False),('ordinary',False),('winner',False),('reverse',True),('ordinary',True)]:
        m=dict(phase='adapt',arm=arm,**{'from':'44','version':'46'},par=p2,changed=changes)
        events=[];saved=None
        snap.write_bytes(initial)
        def adapt_cb(x):
            nonlocal saved
            if 'commit' in x:
                assert saved is None;saved=x['commit'];return
            n,k=q=tuple(x['query'])
            assert len(events)<len(changes) and changes[len(events)]==q
            if q not in qmenu:rep=dict(version='46',status='budget_denied')
            elif fault and q==stop:rep=dict(version='46',status='not_available')
            else:rep=dict(version='46',status='ok',value=b[n].get(k))
            events.append([x,rep])
            assert sum(len(enc(z))+1 for _,z in events)<=8192
            return rep
        # All events counted, reply including status claims consume wire allowance.
        assert len(changes)<=64
        iso.child(m,adapt_cb,snap)
        assert len(events)==len(changes) and saved is not None
        snap.write_bytes(enc(saved));pred=[]
        def terminal_cb(x):
            assert not pred;pred.extend(x['out'])
        iso.child(dict(phase='score',version='46',cases=cases),terminal_cb,snap)
        rows.append(dict(arm=arm,fault=fault,pred=pred,score=scores(pred,[x[0] for x in after]),events=events,
          manifest_bytes=len(enc(m))+1,reply_bytes=sum(len(enc(z))+1 for _,z in events),query_bytes=sum(len(enc(z))+1 for z,_ in events),
          verified_boot_bytes=len(initial),next_state_bytes=len(enc(saved)),checked=saved['checked'],affected=saved['affected']))
    return dict(status='executed',elig=elig,releases=['44','46'],withheld=stop,cases=cases,rows=rows,
       boot_wire_bytes=len(enc(boot))+1,expected46=[o for o,_ in after],expected44=[o for o,_ in before])
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('cldr_gate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);(iso.HERE/'learner.py').write_bytes((P/'learner.py').read_bytes())
        print(enc(suite(iso,Path(sys.argv[1]))).decode())
