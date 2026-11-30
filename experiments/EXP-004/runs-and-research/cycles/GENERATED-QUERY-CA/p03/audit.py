"""Rebuild geometry from rotation/reflection and boards via live-cell scattering."""
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import product
import json,sys
def orb(start):
    out=set()
    for flipped in (False,True):
        p=[(r,-c if flipped else c) for r,c in start]
        for _ in range(4):
            out.add(sum(1<<(3*(r+1)+c+1) for r,c in p))
            p=[(c,-r) for r,c in p]
    return out
A=orb([(-1,-1),(-1,1),(0,-1)])
B=orb([(-1,-1),(0,-1),(0,1)])
assert (min(A),min(B),len(A),len(B),len(A&B))==(13,41,8,8,0)
def ck(x):
    return 0 if x in A else 1 if x in B else None
def old(x):
    c=bool(x&16)
    n=sum(bool(x&(1<<i)) for i in range(9) if i!=4)
    return int(n in ((2,3) if c else (3,6)))
def get(x,coeff):
    k=ck(x)
    return old(x)^(coeff[k] if k!=None else 0)
def legal(x,restricted):
    return not restricted or sum(bool(x&(1<<i)) for i in (0,2,6,8))>=2
plane=list(product(range(7),repeat=2))
def board_state(a,fn):
    v=defaultdict(int)
    for r,c in a:
        for rr,cc in product((-1,0,1),repeat=2):
            v[(r-rr)%7,(c-cc)%7] |= 1<<(3*(rr+1)+cc+1)
    return {p for p in plane if fn(v[p])}
worlds=dict(stable=(0,0),merged=(1,1),split_left=(1,0),split_right=(0,1),restricted=(0,1))
raw=json.load(open(sys.argv[1]))
assert raw['prior']==[int(n in opts) for opts in ((3,6),(2,3)) for n in range(9)]
totals={};seen=set();ledger=Counter()
for r in raw['rows']:
    w,arm=r['world'],r['arm']
    assert (w,arm) not in seen
    seen.add((w,arm))
    restrict=w=='restricted'
    assert r['request']=={'mode':arm,'corners_only':restrict}
    c=worlds[w]
    probes=[13,7] if arm=='fixed' else ([13] if restrict else [13,41])
    labels=[];ops=[];hyp=list(product(range(2),repeat=2))
    assert len(r['trace'])==len(probes)+1 and r['spent']==len(probes)
    for x,(msg,reply,spend) in zip(probes,r['trace'][:-1]):
        assert legal(x,restrict)
        v=get(x,c)
        ledger[arm]+=1
        assert msg=={'op':'probe','x':x} and reply=={'ok':True,'bit':v} and spend==ledger[arm]<=10
        labels.append(v)
        if arm!='fixed':
            choices=[]
            for p in range(512):
                if legal(p,restrict):
                    left=sum(get(p,h)==0 for h in hyp)
                    if 0<left<len(hyp):
                        choices.append((-left*(len(hyp)-left),p))
            assert x==min(choices)[1]
        hyp=[h for h in hyp if get(x,h)==v]
        ops.append([x,len(hyp)])
    pred=list(hyp[0]) if len(hyp)==1 else None
    scans=0 if arm=='fixed' else 4 if arm=='quotient' else 1024
    assert r['trace'][-1]==[dict(op='commit',program=pred,remaining=[list(h) for h in hyp],
                                 examined_masks=scans,fit_calls=len(probes),remaining_trace=ops),None,ledger[arm]]
    s=r['result']
    if pred is None:
        assert s==dict(outcome='refuse',old_wrong=0,wrong_local=None,wrong_steps=None,terminal_old_calls=0)
    else:
        wrong=[x for x in range(512) if x not in probes and get(x,pred)!=get(x,c)]
        steps=[]
        for i,t in enumerate((56,84,112,140,168,196,224,252)):
            a=b={p for j,p in enumerate(plane) if sha256(f'GQCA-03/{i}/{j}'.encode()).digest()[0]<t}
            for _ in range(2):
                a=board_state(a,lambda x:get(x,pred))
                b=board_state(b,lambda x:get(x,c))
                steps.append(len(a^b))
        assert s==dict(outcome='wrong' if wrong or any(steps) else 'pass',old_wrong=0,
                       wrong_local=wrong,wrong_steps=steps,terminal_old_calls=1294)
    totals.setdefault(arm,Counter()).update({s['outcome']:1,'paid_labels':len(probes),'examined_masks':scans,
        'old_calls_in_fit':len(probes),'old_calls_in_assessment':s['terminal_old_calls'],
        'scored_terminal_masks':(512-len(probes)) if pred else 0})
assert seen==set(product(worlds,('quotient','ordinary','fixed')))
print(json.dumps({'rows':len(seen),'arms':totals},indent=2,sort_keys=True))
