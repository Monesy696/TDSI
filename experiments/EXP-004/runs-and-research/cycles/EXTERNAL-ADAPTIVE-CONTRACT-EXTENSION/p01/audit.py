import hashlib,json,sys
from pathlib import Path
from jsonschema import Draft7Validator,Draft202012Validator
x=json.loads(Path(sys.argv[1]).read_bytes());src=Path(sys.argv[2])/'validation/tests'
q={'legacy':('ref-legacy.json','ref overrides any sibling keywords',Draft7Validator),
   'conjoin':('ref.json','ref applies alongside sibling keywords',Draft202012Validator)}
def enc(a):return json.dumps(a,sort_keys=True,separators=(',',':')).encode()
def sha(a):return hashlib.sha256(enc(a)).hexdigest()
def ref(cls,k,z,add=None):
    # Independent construction using a different local anchor name.
    doc={'definitions':{'sample':{'type':k}},'$ref':'#/definitions/sample'}
    if add is not None:doc['minimum']=add
    return cls(doc).is_valid(z)
old={d:[ref(cls,'array' if k=='A' else 'integer',v) for k,v in x['old_items']] for d,(_,_,cls) in q.items()}
assert old['legacy']==old['conjoin']==x['old_first']
prefix=0
for a,b,c in x['shared_prefix']:
    assert all(ref(cls,'array' if a['slot']=='A' else 'integer',a['x'])==b['value'] for _,_,cls in q.values())
    assert len(enc(a))+len(enc(b))+2==c;prefix+=c
res={}
for d,(f,desc,cls) in q.items():
    root=json.loads((src/f).read_bytes())
    group,=[z for z in (root['tests'] if isinstance(root,dict) else root) if z.get('description')==desc]
    truth=[t['valid'] for t in group['tests']]
    assert len(truth)==3 and truth==[cls(group['schema']).is_valid(t['data']) for t in group['tests']]
    rows={}
    for a,r in x['cases'][d].items():
        assert r['old']==old[d] and r['unsupported']==[None]
        assert r['checkpoint_sha']==sha(x['fitted']) and len(r['official'])==3
        c=sum(y==t for y,t in zip(r['official'],truth));j=r['official'].count(None)
        assert (c,j)==((3,0) if a in ('active','ordinary','declared') else (0,3) if a in ('fixed','stale') else (3,0) if d=='legacy' else (2,0))
        paid=0;request=None
        for m,y,n in r['ledger']:
            request=m['x'];assert ref(cls,'integer',request,10)==y['value']
            assert len(enc(m))+len(enc(y))+2==n;paid+=n
        rows[a]=dict(exact=c,wrong=3-c-j,refused=j,extension_bytes=paid,request=request,old=len(r['old']),snapshot=r['snapshot_bytes'])
    res[d]=rows
print(json.dumps(dict(shared_teach_bytes=prefix,old_controls=len(x['old_items']),official=6,results=res),indent=2,sort_keys=True))
