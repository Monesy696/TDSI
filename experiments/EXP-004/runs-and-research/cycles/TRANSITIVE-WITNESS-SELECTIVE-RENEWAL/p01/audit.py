"""Evaluate full source with a small independently coded W3C rule interpreter."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes())
def ser(q):return json.dumps(q,sort_keys=True,separators=(',',':')).encode()
def checksum(x):return hashlib.sha256(x).hexdigest()
def scan(d,f,rank=0):
    for n in ET.fromstring(d[f]):
        tag=n.tag.split('}',1)[-1]
        if tag in ('import','include'):
            yield from scan(d,n.attrib['href'],rank-(tag=='import'))
        elif tag=='template':
            yield (rank,int(n.attrib['priority']),n.attrib['match'].split('@')[1][0],n.text)
def expected(epoch,scope,q,p):
    return max((x for x in scan(r['fixtures'][epoch][scope],'main.xsl') if x[2] in q),key=lambda t:(t[0],t[1]))[3]+p
def score(values,gold):
    assert len(values)==len(gold)
    return dict(Counter('refuse' if v is None else 'ok' if v==b else 'wrong' for v,b in zip(values,gold)))
w={}
for epoch,m in r['fixtures'].items():
    z=[expected(epoch,*s) for s in r['cases']]
    assert z==r['truth'][epoch];w[epoch]=z
assert [i for i,(a,b) in enumerate(zip(w['same'],w['change'])) if a!=b]==[10,11,13]
assert r['fixtures']['same']['first']==r['fixtures']['change']['first']
assert [k for k in r['fixtures']['same']['other'] if r['fixtures']['same']['other'][k]!=r['fixtures']['change']['other'][k]]==['bridge.xsl']
metrics={}
def phase(s,epoch):
    x=s['input']
    wire=len(ser(x))+len(ser(s['output']))+2
    if x.get('valid'):
        for k,t in x['manifest'].items():
            source=r['fixtures'][epoch][k]
            assert t=={'whole':checksum(ser(source)),'root':checksum(source['main.xsl'].encode())}
    native_bytes=0; deliveries=0
    for req,reply,n in s['trace']:
        assert n==len(ser(req))+len(ser(reply))+2
        wire+=n
        if reply['ok']:
            deliveries+=1
            v=expected(epoch,req['scope'],req['match'],reply['payload'])
            assert reply['value']==v
            native_bytes+=len(v.encode())
    assert deliveries==s['paid'] and wire==s['wire']
    return native_bytes
assert r['old_truth']==[expected('same',*a) for a in r['oldtest']['input']['cases']]==r['oldtest']['output']['values']
for arm,h in r['results'].items():
    assert h['init_eval']['output']['values']==w['same']
    for epoch,c in h['variants'].items():
        parts=[r['teach'],r['oldtest'],h['initial'],h['init_eval'],c['pre'],c['prescore'],c['renew'],c['postscore']]
        out={}
        amount=[phase(p,'same' if i<4 else epoch) for i,p in enumerate(parts)]
        assert sum(p['wire'] for p in parts)==c['wire']<=8192
        assert sum(p['paid'] for p in parts)<=9
        for t in ['prescore','postscore']:
            vals=c[t]['output']['values']
            assert all(vals[i]==w[epoch][i] for i,z in enumerate(r['cases']) if len(z[1])==1)
            for n in ['first','other']:
                inds=[i for i,z in enumerate(r['cases']) if z[0]==n and len(z[1])>=2]
                out[t+'/'+n]=score([vals[i] for i in inds],[w[epoch][i] for i in inds])
        bought=c['renew']['paid']
        if arm=='bad-proof':
            assert all(q=={'refuse':4} for q in out.values()) and bought==0
        elif epoch=='same':
            assert all(q=={'ok':4} for q in out.values()) and bought==0
        elif arm in ('ordinary','indexed'):
            assert out['prescore/first']==out['postscore/first']==out['postscore/other']=={'ok':4}
            assert out['prescore/other']=={'refuse':4} and bought==1
        elif arm=='global':
            assert out['postscore/other']=={'ok':4} and out['postscore/first']=={'refuse':4} and bought==1
        elif arm=='root-only':
            assert out['postscore/other']=={'ok':1,'wrong':3} and bought==0
        metrics[arm+'/'+epoch]=dict(counts=out,native_observed_b=sum(amount),wire=c['wire'],renewal_observations=bought,state_bytes=len(ser(c['renew']['output']['state'])))
for n,z in r['alternative_triples'].items():
    tokens=[z[1].split('|')[0],z[0].split('|')[0],z[2].split('|')[0]]
    assert len(set(tokens))==3 and z[0]==expected('same',n,'ABC','alt') and z[1]==tokens[0]+'|alt'
print(json.dumps(dict(metrics=metrics,spec_cases=len(r['cases'])*2,changed_native=[10,11,13]),sort_keys=True,indent=2))
