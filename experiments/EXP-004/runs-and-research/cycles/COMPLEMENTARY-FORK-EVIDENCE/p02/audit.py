import hashlib,json,os,subprocess,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes()); base=Path(sys.argv[2]).resolve(); ticks=x['probes']; n=len(ticks)
def encode(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def offset(key,t):
    s=subprocess.check_output(['date','-d',f'@{t}','+%::z'],env={**os.environ,'TZ':':'+str(base/key),'LC_ALL':'C'},text=True).strip()
    a,b,c=map(int,s[1:].split(':'))
    return (1 if s[0]=='+' else -1)*(3600*a+60*b+c)
truth={}
for key in ('N','X','J','O'):
    truth[key]=[offset(key,t) for t in ticks]
    obj=x['nodes'][key]
    assert all(any(lo<=t<hi and z==o for lo,hi,z in obj['parts']) for t,o in zip(ticks,truth[key]))
targs=dict(difference=[],mixed=[],sum=[],new_york=truth['N'])
for n0,j,u,o in zip(*(truth[k] for k in ('N','J','X','O'))):
    targs['difference'].append(n0-j);targs['sum'].append(n0+j-2*u)
    targs['mixed'].append(n0-j-u+o)
assert targs['difference']!=targs['mixed']
info=x['new_source']; assert info['bytes']==len(encode(info['request']))+len(encode(info['response']))+2
assert x['nodes']['J']['id']==hashlib.sha256(encode(info['response'])).hexdigest()
allout={}
for name,arm in x['arms'].items():
    assert [s['phase'] for s in arm['results']]==['all','revoked','alias']
    parts={}
    for r in arm['results']:
        initial=r['phase']=='all';keys=sorted(x['nodes'] if initial else {'J','O','N'})
        snapshot={k:x['nodes'][k] for k in keys}
        assert r['readable']==keys and hashlib.sha256(encode(snapshot)).hexdigest()==r['hash']
        if r['phase']=='alias':assert r['event']['node']['id']==x['nodes']['X']['id'] and 'X' not in r['readable']
        if r['phase']=='revoked':assert r['event']['id']==x['nodes']['X']['id']
        ss={}
        for k,p in r['out'].items():
            assert len(p)==n
            c=sum(y==z for y,z in zip(p,targs[k]))
            w=sum(y is not None and y!=z for y,z in zip(p,targs[k]));j=p.count(None)
            if name=='unsafe' and k=='mixed': assert w>0
            elif k in ('sum','mixed') and not initial or k=='difference' and not initial and name=='ancestor':assert (c,w,j)==(0,0,n)
            else:assert (c,w,j)==(n,0,0)
            ss[k]=[c,w,j]
        parts[r['phase']]=dict(counts=ss,calls=r['calls'],bytes=r['retained_bytes'],event_bytes=r['event_bytes'])
    allout[name]=parts
assert allout['typed']==allout['exact']
print(json.dumps(dict(probes=n,new_source=info['bytes'],arms=allout),indent=2,sort_keys=True))
