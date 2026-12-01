import base64,ctypes as C,ctypes.util,hashlib,json,lzma,sys
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[2]
x=json.loads(Path(sys.argv[1]).read_bytes());u={}
for k,(name,h) in x['prior'].items():
 p=root/name/'p01/results/primary.json.xz.b64';raw=lzma.decompress(base64.b64decode(p.read_bytes()))
 assert hashlib.sha256(raw).hexdigest()==h;u[k]=json.loads(raw)
prefix=(root/'COMPOSED-QUESTIONS-UNICODE-ORDER/p01/audit.py').read_text().split('lib=C.CDLL',1)[1].split('\nm={',1)[0]
exec('lib=C.CDLL'+prefix)
ctx['nfd']=inst('unorm2_getNFDInstance');ccc=fn('u_getCombiningClass',C.c_uint8,[I])
r=x['results'];edges=dict(x['old_edges']);assert edges==dict(u['chunk']['results']['indexed']['fit']['output']['state']['edges'])
pairs=sorted(edges);base=pairs[0][0];a,b=(s[1] for s in pairs);g,d=x['blockers']
assert ccc(ord(g))==ccc(ord(a))==ccc(ord(b))>ccc(ord(d))>0
def truth(c):
 t='|'.join(c['fields']);n=icu('nfc',t)
 if c['kind']!='old':return n
 l,h=icu('nfkc',icu('fold',t)),icu('fold',icu('nfkc',t));return [n,l,h,l!=h]
def size(a):return len(json.dumps(a,sort_keys=True,separators=(',',':')).encode())+1
m={};ep=r['indexed']['test']['input']['cases'];y=list(map(truth,ep));assert y==x['truth']
for arm,l in r.items():
 f,t=l['fit'],l['test'];state=f['output']['model']
 assert t['input']['cases']==ep and not t['receipts']
 seen=Counter();physical=0
 for a1,rep,n in f['receipts']:
    assert rep['value']==icu(a1['op'],a1['word']) and n==size(a1)+size(rep)
    seen[a1['op']]+=1;physical+=len(rep['value'].encode())
 assert seen=={'nfd':6,'nfc':2 if arm=='nopilot' else 4}
 assert all(state['rank'][z]==(None if arm=='stale' and z==b else (ccc(ord(z))>ccc(ord(a)))-(ccc(ord(z))<ccc(ord(a)))) for z in (a,b,g,d))
 assert state['program']=={'indexed':'relative','ordinary':'relative','never':'none','always':'all','stale':'relative','nopilot':None}[arm]
 assert state['fit_options']==(['none','all','relative'] if arm=='nopilot' else ['relative'])
 vals=t['output']['out'];q={k:Counter() for k in ['old','new','unknown']};assert len(y)==len(vals)
 for c,v,e in zip(ep,vals,y):q[c['kind']]['refuse' if v is None else 'exact' if v==e else 'wrong']+=1
 expected={'indexed':{'exact':8},'ordinary':{'exact':8},'never':{'exact':6,'wrong':2},'always':{'exact':4,'wrong':4},'nopilot':{'refuse':8},'stale':{'refuse':8}}
 assert q=={'old':{'exact':6},'new':expected[arm],'unknown':{'refuse':2}}
 for z in (f,t):
    assert z['wire']==size(z['input'])+size(z['output'])+sum(w[2] for w in z['receipts'])
 m[arm]=dict(scores=q,physical_bytes=physical,read_kinds=seen,wire=f['wire']+t['wire'],state_bytes=t['snapshot'])
print(json.dumps(dict(metrics=m,icu=lib._name,native_relative_classes={z:ccc(ord(z)) for z in (a,b,g,d)},prior_hashes={k:h for k,(_,h) in x['prior'].items()}),sort_keys=True,indent=2))
