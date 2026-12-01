import base64,json,os,subprocess,sys
from pathlib import Path
a=json.loads(Path(sys.argv[1]).read_bytes());p=Path(sys.argv[2]).resolve()
def native(z,t):
    s=subprocess.check_output(['date','-d',f'@{t}','+%::z'],text=True,env={**os.environ,'TZ':':'+str(p/z),'LC_ALL':'C'}).strip()
    h,m,ss=map(int,s[1:].split(':'));return (3600*h+60*m+ss)*(1 if s[0]=='+' else -1)
t=a['terminal_utc'];ns=[native('newer',i) for i in t];oset=[native('older',i) for i in t];o=[native('older',i) for i in a['old_times']]
diff=[x-y for x,y in zip(ns,oset)];r={}
def count(v,w):
    assert len(v)==len(w)
    return [sum(x==y for x,y in zip(v,w)),sum(x is not None and x!=y for x,y in zip(v,w)),v.count(None)]
for k,x in a['rows'].items():
    for tag in ['before','between','final']:
        assert x[tag]['old']==o and x[tag]['foreign'] is None and x[tag]['ambient_namespace']=='masked'
    assert x['between']['new']==[None]*72
    n=count(x['final']['new'],ns);d=count(x['final']['difference'],diff)
    cost=0
    for msg in x['ledger']:
        rep=msg['reply']
        if 'b64' in rep:assert base64.b64decode(rep['b64'])==(p/('older' if rep['epoch']=='2025a' else 'newer')).read_bytes()
        cost+=msg['bytes'];assert sum(len(json.dumps(msg[z],sort_keys=True,separators=(',',':')).encode())+1 for z in ('req','reply'))==msg['bytes']
    if k in ('typed','ordinary'):assert n==d==[72,0,0]
    elif k=='blind':assert n[1]>0 and d[1]==n[1]
    else:assert n==d==[0,0,72]
    r[k]=dict(offset=n,difference=d,steps=x['stages'],bytes=cost,model_bytes=x['model_bytes'],receipts=len(x['ledger']))
assert r['typed']==r['ordinary']
print(json.dumps(dict(arms=r,case_count=len(t),actual_mismatch=sum(bool(v) for v in diff)),sort_keys=True,indent=2))
