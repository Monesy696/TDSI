import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])/'template_split'
def load(kind):
    return {k:v.split() for k,v in [line[4:].split(' OUT: ') for line in (p/f'tasks_{kind}_template_around_right.txt').read_text().splitlines()]}
tr,te=load('train'),load('test')
x=json.loads(Path(sys.argv[2]).read_bytes())
a='jump around right twice';b='walk around right';c='look around right'
out={}
targets=sorted(q for q in te if q not in (a,b,c) and 'turn around right' not in q)
assert x['target']==targets and x['anchor_trace']==te[a]
assert all('around' not in k for key in ('atoms','direction') for k in x['retained'][key])
turn='I_TURN_RIGHT'
bank=[(k,t,[turn,'I_WALK']*k if t else ['I_WALK',turn]*k) for k in range(2,6) for t in (True,False)]
n=x['anchor']['count'];t=te[b][0]==turn
assert n==te[a].count(turn)//2
assert len({tuple(v) for k,i,v in bank if k==n})==2
assert len({tuple(v) for k,i,v in bank if i==t})==4
assert len({tuple(v) for k,i,v in bank if k==n and i==t})==1
for r in x['rows']:
    arm=r['arm']; lives=arm in ('restore','ordinary','cold_two')
    costs=[]
    for rec in r['ledger']:
        msg=rec['reply']; q=rec['request']['in']
        assert msg['out']==({'first_turn':t} if q=='order' else {'turns':te[c].count(turn)})
        costs.append(len(json.dumps(msg,sort_keys=True,separators=(',',':')).encode())+1)
        assert costs[-1]==rec['wire_bytes']
    assert len(costs)==(2 if arm=='cold_two' else 0 if arm=='erased' else 1)
    assert len(r['pred'])==len(targets) and r['old']==[tr[q] for q in x['old']]
    counts=dict(exact=0,wrong=0,refuse=0,cost=sum(costs),old=len(r['old']),calls=r['calls'],snapshot_bytes=r['snapshot_bytes'])
    for q,v in zip(targets,r['pred']):
        counts['refuse' if v is None else 'exact' if v==te[q] else 'wrong']+=1
    if not lives: assert counts['refuse']==len(targets)
    out[arm]=counts
assert set(out)=={'erased','restore','ordinary','cold','cold_two','stale'}
print(json.dumps(dict(arms=out,terminal=len(targets),legal=3,candidates={'count_only':2,'order_only':4,'both':1}),indent=2,sort_keys=True))
