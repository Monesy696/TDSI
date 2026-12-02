import hashlib,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator
d=json.loads(Path(sys.argv[1]).read_text())
def sig(x):return hashlib.sha256(x.encode()).hexdigest()
def eval_native(text,items):
    meet=Draft202012Validator(json.loads(text))
    return [not list(meet.iter_errors(v)) for v in items]
result={}
for w,z in d['worlds'].items():
    result[w]={}
    for n,a in z['arms'].items():
        streams={}
        left=a['cap'];spend=0
        for name,q,size,total,raw in a['events']:
            if left<q:
                assert size==0 and raw is None and spend==total
                continue
            assert size==len(raw.encode()) and q>=size
            spend+=size;left-=size
            assert spend==total
            streams.setdefault(name,[]).append(raw)
        assert spend==a['total'] and a['guards']==[None,None,None]
        o=streams['producer-old-v0'][0];p=streams['producer-new-v1'][0]
        assert o==streams['producer-old-v1'][0]==streams['client-old-initial'][0]
        assert {'epoch':0,'role':'validator','old':sig(o)}==json.loads(streams['auth-v0'][0])
        assert {'epoch':1,'role':'validator','old':sig(o),'new':sig(p)}==json.loads(streams['auth-v1'][0])
        baseline=sum(len(t[0].encode()) for k,t in streams.items() if k in (
            'producer-old-v0','producer-old-v1','producer-new-v1','client-old-initial','auth-v0','auth-v1'))
        assert a['cap']==baseline+len(o)+70
        assert z['terminal']==eval_native(p,d['terms'])
        assert z['older']==a['old_after']==a['old_before']==eval_native(o,d['old_terms'])
        paid=[json.loads(x) for x in streams.get('native-observation',[])]
        assert paid==a['observed']
        assert [v['y'] for v in paid]==eval_native(p,[v['x'] for v in paid])
        if n=='source-direct':
            assert streams.get('authorized-whole-new-schema')==[p]
        after=sum(len(t.encode()) for k,tape in streams.items() for t in tape if k in ('native-observation','authorized-whole-new-schema'))
        assert after+a['pre_new']==a['total']
        v=a['new'];assert len(v)==len(z['terminal'])
        result[w][n]=dict(cap=a['cap'],actual=spend,common=baseline,proof=sum(len(streams[k][0]) for k in ('auth-v0','auth-v1')),
            old_exact=len(a['old_after']),old_repeat=sum(len(t) for t in streams.get('client-old-repeat',[])),
            fresh_bytes=after,native_calls=len(paid),
            correct=sum(x==y for x,y in zip(v,z['terminal'])),wrong=sum(x is not None and x!=y for x,y in zip(v,z['terminal'])),
            refused=v.count(None),denied=sum(x[-1] is None for x in a['events']),model=a['model'])
print(json.dumps(dict(worlds=result,interpreter=list(sys.version_info[:3])),indent=2,sort_keys=True))
