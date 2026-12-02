"""Separate audit: scatter translated live bits, direct geometric classes."""
from collections import Counter,defaultdict
from itertools import product
import hashlib,json,sys
record=json.load(open(sys.argv[1]))
raw_prior=record['prior']
assert raw_prior==[int(n in t) for t in ((3,6),(2,3)) for n in range(9)]
menu=(3,10,5,33,257)
classes=((3,1),(10,2),(5,4),(33,5),(257,8))
def denom(x): return bool(x & 16), len([i for i in (1,2,4,8,32,64,128,256) if x & i])
def old(x):
    c,n=denom(x)
    return int(n in ((2,3) if c else (3,6)))
def geometry(x):
    vals=[divmod(i,3) for i in range(9) if x & (1<<i)]
    assert len(vals)==2
    return sum((a-b)**2 for a,b in zip(*vals))
def truth(x,world):
    if denom(x)==(False,2):
        if world=='alias' and x in (40,130):
            return 0
        return int(world!='stable' and geometry(x)==4)
    return old(x)
assert {geometry(x) for x in menu}=={1,2,4,5,8}
assert all(x not in menu and geometry(x)==4 for x in (40,130))
assert all(truth(x,'distance')==truth(x,'alias') for x in menu)
plane=list(product(range(7),repeat=2))
def board_step(live,fn):
    bits=defaultdict(int)
    for r,c in live:
        for dy,dx in product((-1,0,1),repeat=2):
            bits[((r-dy)%7,(c-dx)%7)] |= 1 << (3*(dy+1)+dx+1)
    return {p for p in plane if fn(bits[p])}
def rescore(score,mode,patch,world):
    calls=0
    def predict(x):
        nonlocal calls
        if denom(x)!=(False,2):
            calls+=1
            return old(x)
        calls+=int(mode=='residual')
        return patch[str(geometry(x))]
    wrong=[x for x in range(512) if x not in menu and predict(x)!=truth(x,world)]
    steps=[]
    for i,t in enumerate((36,64,96,112,128,160,192,224)):
        a=b={p for j,p in enumerate(plane) if hashlib.sha256(f'GQCA-02/{i}/{j}'.encode()).digest()[0]<t}
        for _ in range(2):
            a=board_step(a,predict)
            b=board_step(b,lambda x:truth(x,world))
            steps.append(len(a^b))
    assert score==dict(verdict='wrong' if wrong or any(steps) else 'pass',
                       old_wrong=0,local_wrong=wrong,board_mismatches=steps,terminal_old_calls=calls)
totals={};seen=set();ledger=Counter()
for r in record['rows']:
    w,arm=r['world'],r['arm']; pair=(w,arm)
    assert pair not in seen
    seen.add(pair)
    trace=r['trace']
    assert len(trace)==6 and r['spent']==5
    bits=[]
    for x,(request,response,cost) in zip(menu,trace[:-1]):
        bit=truth(x,w);bits.append(bit)
        ledger[arm]+=1
        assert request=={'op':'probe','x':x} and response=={'ok':True,'bit':bit}
        assert ledger[arm]==cost<=15
    cm,reply,cost=trace[-1]
    assert cm['op']=='commit' and reply is None and cost==ledger[arm]
    s=r['score']
    if arm in ('residual','exact'):
        p={str(dist):y for (_,dist),y in zip(classes,bits)}
        assert cm['program']=={'kind':'residual' if arm=='residual' else 'absolute','patch':p}
        assert cm['old_calls']==([[x,0] for x in menu] if arm=='residual' else [])
        assert cm['hypotheses_or_masks']==(32 if arm=='exact' else 0)
        rescore(s,arm,p,w)
    else:
        assert cm['program'] is None and cm['old_calls']==[]
        assert cm['hypotheses_or_masks']==(512 if arm=='orbit' else 0)
        assert s==dict(verdict='refuse',old_wrong=None if arm=='cold' else 0,local_wrong=[],board_mismatches=[],terminal_old_calls=0)
    totals.setdefault(arm,Counter()).update({s['verdict']:1,'paid_labels':r['spent'],
        'fit_old_calls':len(cm['old_calls']),'terminal_old_calls':s['terminal_old_calls'],
        'wrong_local_masks':len(s['local_wrong']),'wrong_board_cells':sum(s['board_mismatches'])})
assert seen==set(product(('stable','distance','alias'),('residual','exact','orbit','cold')))
print(json.dumps({'rows':len(seen),'arms':totals},indent=2,sort_keys=True))
