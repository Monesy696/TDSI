"""Archive provenance, microscopic deleted-state audit and independent exhaustive certificate."""
import base64,hashlib,itertools,json,lzma,sqlite3,sys
from pathlib import Path
P=Path(__file__).resolve().parent
b=Path(sys.argv[1]).read_bytes();v=json.loads(b)
prior=lzma.decompress(base64.b64decode((P.parent.parent/'NOVEL-EVIDENCE-ECONOMICS/p02/results/primary.json.xz.b64').read_bytes()))
sha=lambda o:hashlib.sha256(o).hexdigest()
canon=lambda o:json.dumps(o,sort_keys=True,separators=(',',':')).encode()
size=lambda o:len(canon(o))+1
assert sha(prior)==v['prior_pin']
path,=[r for r in json.loads(prior)['rows'] if (r['prior_n'],r['world'],r['arm'])==(3,'timely','reserve')]
def eligible(t):return t['rep']['version']=='v1'
packets={t['req']['buy']:[int(f,16) for f in t['rep']['fields']] for s in path['stages'] for t in s['transactions'] if eligible(t)}
A=packets['a']+packets['c']; K=packets['k']
assert v['prior_snapshot_sha']==path['stages'][-1]['snapshot_sha256']
db=sqlite3.connect(':memory:')
def sql(s,p):return db.execute(s,p).fetchone()[0]
def o(x):return sql('select (3*?+7)%101',(x,))
def a(x,M=A):return sql('select (?*?+?)%101',(M[0],o(x),M[1]))
def k(z):return sql('select (?*?+?)%101',(K[0],z,K[1]))
assert v['anchor']==dict(x=5,r=k(a(5)))
xs=v['terminal_x']; assert not set(xs)&{5,7,17,43,61,87,97}
truth={t:[{'O':o(x),'K':k(o(x)),'A':a(x),'R':k(a(x))}[t] for x in xs] for t in 'OKAR'}
assert v['initial_deprivation']['out']=={k:y if k in 'OK' else [None]*len(xs) for k,y in truth.items()}
put=[]
for r in v['rows']:
    s=r['before'];assert set(s)==({'K','O','scope','rel'} if 'rel' in s else {'K','O','scope'})
    assert s['K']==K and s['O']==[3,7,101] and s['scope']=='cart-v1'
    xanchor=s.get('rel')
    if xanchor is not None:assert xanchor['x']==5 and xanchor['r']==v['anchor']['r']
    assert sha(canon(s))==r['before_sha'] and len(canon(s))==r['before_bytes']
    hist=[]
    for t in r['receipt_events']:
        xx=t['req']['ask'];z=t['ack']
        assert z['a']==a(xx) and z['x']==xx and t['wire']==size(t['req'])+size(z)
        if z['scope']==s['scope']:hist.append([xx,z['a']])
        else:assert r['arm']=='stale_receipt' and z['scope']=='cart-v0'
    # Enumerate pairs with plain modular checks, separately from learner and SQLite.
    alive=[]; before=[]
    for u,w in itertools.product(range(101),repeat=2):
        ff=lambda xx:(u*((3*xx+7)%101)+w)%101
        if xanchor is not None and xanchor['scope']==s['scope'] and (K[0]*ff(5)+K[1])%101!=xanchor['r']:continue
        before.append((u,w))
        if all(ff(x)==y for x,y in hist):alive.append((u,w))
    assert len(before)==(101 if xanchor and xanchor['scope']==s['scope'] else 10201)
    assert r['after']['accept']==hist and r['wire']==sum(t['wire'] for t in r['receipt_events'])
    assert r['after_bytes']==len(canon(r['after']['state']))
    eligible_unique=(len(alive)==1)
    if eligible_unique:
        assert alive==[tuple(A)] and r['after']['state']['A']==A and r['after']['state']['R']==['A','K']
    else:
        assert 'A' not in r['after']['state'] and 'R' not in r['after']['state']
    assert bool(r['after']['cert']['det'])==eligible_unique
    assert len({tuple((u*o(x)+w)%101 for x in xs) for u,w in alive})==len(alive)
    exp={t:y if t in 'OK' or eligible_unique else [None]*len(xs) for t,y in truth.items()}
    assert r['output']==exp
    assert r['scores']=={k:dict(correct=sum(a0==b0 for a0,b0 in zip(exp[k],truth[k],strict=True)),wrong=0,refuse=exp[k].count(None)) for k in truth}
    put.append(dict(arm=r['arm'],left=len(before),remaining=len(alive),recovered=eligible_unique,wire_bytes=r['wire'],accepted=len(hist)))
assert len(put)==8
print(json.dumps(dict(status='PASS',raw_sha256=sha(b),arms=put),indent=2,sort_keys=True))
