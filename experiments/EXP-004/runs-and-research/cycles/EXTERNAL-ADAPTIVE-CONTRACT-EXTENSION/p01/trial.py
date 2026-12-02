import hashlib,importlib.metadata as im,json,sys,tempfile,types
from pathlib import Path
from jsonschema import Draft7Validator, Draft202012Validator
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
PIN='e2a68a15cd490750fd6b95e604e4054d7d978d1f'
SPECS={'legacy':('ref-legacy.json','5f4dd923ef9e4271a395f3dc490fd4713003b0d810453ce2b1369377ac35b66e','ref overrides any sibling keywords'),
       'conjoin':('ref.json','767059bc5d2f3c3b82c44e25979f581baab14ca2379765445e71e346bb36cd93','ref applies alongside sibling keywords')}
STACK={'jsonschema':'4.26.0','attrs':'26.1.0','referencing':'0.37.0','rpds-py':'2026.6.3','jsonschema-specifications':'2025.9.1'}
E='local-ref-epoch-1'
D={'legacy':Draft7Validator,'conjoin':Draft202012Validator}
ARMS=('active','ordinary','fixed','stale','unsafe','declared')
menu=['x',-7,0,10,20]
old=[['I',14.0],['I',True],['I',1.5],['I',-231],['A',[3,4]],['A',{}],['A',None],['A',0]]
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(x):return hashlib.sha256(x).hexdigest()
def observe(cls,typ,x,extension=False):
    s={'definitions':{'atom':{'type':typ}},'$ref':'#/definitions/atom'}
    if extension:s['minimum']=10
    return cls(s).is_valid(x)
def fixtures(src,d):
    f,pin,n=SPECS[d];b=(src/'validation/tests'/f).read_bytes();assert h(b)==pin
    rows=json.loads(b);rows=rows['tests'] if isinstance(rows,dict) else rows
    x,=[z for z in rows if z.get('description')==n]
    s=x['schema']['properties']['foo']; assert s['maxItems']==2 and all(set(t['data'])=={'foo'} for t in x['tests'])
    return [t['data']['foo'] for t in x['tests']]
def run(iso,src):
    prefix=[];fit=[]
    def train(m):
        if m['op']=='commit':fit.append(m);return
        which='A' if len(prefix)<3 else 'I';test=[[],2,'atom'][len(prefix)%3]
        assert m==dict(op='query',slot=which,x=test)
        y=dict(value=observe(D['conjoin'],{'A':'array','I':'integer'}[which],test))
        prefix.append([m,y,len(e(m))+len(e(y))+2]);return y
    iso.child(dict(phase='oldfit',teach=[[],2,'atom'],epoch=E),train)
    assert len(prefix)==6 and sum(z[2] for z in prefix)<=2048 and len(fit)==1
    before=fit[0]['program'];snap=iso.HERE/'snapshot'
    def evalp(s,kind,items):
        snap.write_bytes(e(s));r=[]
        iso.child(dict(phase='test',kind=kind,epoch=E,maximum=2,items=items),lambda m:r.append(m),snap)
        assert len(r)==1 and len(r[0]['out'])==len(items) and r[0]['op']=='predictions'
        return r[0]['out']
    first=evalp(before,'old',old)
    assert first==[observe(D['conjoin'],'array' if k=='A' else 'integer',v) for k,v in old]
    out={}
    for d,cls in D.items():
        held=fixtures(src,d)
        arms={}
        for a in ARMS:
            vals=[];ledger=[]
            def learn(m):
                if m['op']=='commit':vals.append(m);return
                assert not ledger and not vals and a!='declared' and m['op']=='query' and m['x'] in menu
                rep=dict(value=observe(cls,'integer',m['x'],True),epoch='obsolete' if a=='stale' else E)
                cost=len(e(m))+len(e(rep))+2;assert cost<=256
                ledger.append([m,rep,cost]);return rep
            inp=dict(phase='extend',arm=a,menu=menu,minimum=10)
            if a=='declared':inp['declaration']=d
            snap.write_bytes(e(before));iso.child(inp,learn,snap)
            assert len(vals)==1 and len(ledger)==(a!='declared')
            prog=vals[0]['program']
            arms[a]=dict(ledger=ledger,commit=vals[0],snapshot_bytes=len(e(prog)),checkpoint_sha=h(e(before)),
                         official=evalp(prog,'official',held),old=evalp(prog,'old',old),unsupported=evalp(prog,'custom',[{}]))
        out[d]=arms
    return dict(cases=out,old_items=old,old_first=first,fitted=before,shared_prefix=prefix,versions=STACK,suite=PIN)
if __name__=='__main__':
    assert {k:im.version(k) for k in STACK}==STACK
    sys.path.insert(0,str(G));iso=types.ModuleType('schemagate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(run(iso,Path(sys.argv[1]))).decode())
