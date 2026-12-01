import hashlib,importlib.metadata,json,sys
from pathlib import Path
from jsonschema import Draft201909Validator as V19,Draft202012Validator as V20
from referencing import Registry,Resource
src=Path(sys.argv[2])/'validation/tests/vocabulary.json';b=src.read_bytes()
x=json.loads(Path(sys.argv[1]).read_bytes())
assert hashlib.sha256(b).hexdigest()==x['receipt'] and len(b)==x['payload_bytes'] and x['new_source_raw']==0
d=json.loads(b)['tests'];keys=[str(i) for i in range(len(d))]
labels={k:[t['valid'] for t in g['tests']] for k,g in zip(keys,d)}
res={};diag={}
assert importlib.metadata.version('jsonschema')=='4.26.0'
for k,g in zip(keys,d):
    cc=V19 if g['compatibility']=='=2019' else V20
    ms=g['externalSchemas'];uri=g['schema']['$schema']
    assert x['profiles'][uri]==dict(dialect=ms[uri]['$schema'],vocabulary=ms[uri]['$vocabulary'])
    registry=Registry().with_resources([(n,Resource.from_contents(v)) for n,v in ms.items()])
    diag[k]=[cc(g['schema'],registry=registry).is_valid(t['data']) for t in g['tests']]
def measure(p):
    assert len(p)==len(labels)
    passn=wrong=no=0
    for k,t in labels.items():
        assert len(p[k])==len(t)
        for a,b in zip(p[k],t):
            if a is None:no+=1
            elif a==b:passn+=1
            else:wrong+=1
    return [passn,wrong,no]
for arm,row in x['models'].items():
    p=row['prediction']
    assert p['old']=={'legacy':[True,True,False],'conjoin':[True,False,False]}
    assert all(p['new'][c]==[None] for c in ('unknown-required','mismatch-uri'))
    m=measure({k:p['new'][k] for k in keys})
    if arm in ('typed','ordinary'):assert m==[10,0,0]
    elif arm in ('no_reinvest','stale'):assert m==[0,0,10]
    else:assert m==[8,2,0]
    res[arm]=dict(outcome=m,bytes=row['bytes'],fit_input_bytes=row['fit_input_bytes'],old=6,refused_unsupported=2)
res['native_diagnostic']=dict(outcome=measure(diag),actual=diag,expected=labels)
print(json.dumps(res,indent=2,sort_keys=True))
