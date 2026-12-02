"""Independently fit/change annual intervals and rescore wall ranges."""
from collections import Counter
from datetime import datetime,timezone
from hashlib import sha256
from itertools import product
import json,sys
r=json.load(open(sys.argv[1]))
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def bounds(y):return [int(datetime(z,1,1,tzinfo=timezone.utc).timestamp()) for z in (y,y+1)]
def make(m,ends,g=(0,0)):
    (s,lo,hi),(f,other,back)=m['edges']
    assert lo==back==m['offset'] and other==hi
    return [(ends[0],s+g[0],lo),(s+g[0],f+g[1],hi),(f+g[1],ends[1],back)]
def at(intervals,t):
    for left,right,v in intervals:
        if left<=t<right:return v
    raise ValueError(t)
def inverse(intervals,w):return sorted(w-v for a,b,v in intervals if a+v<=w<b+v)
def check_score(row,p):
    t=row['score']; caps=bounds(row['year'])
    old=make(row['bootstrap'],caps); truth=make(t['assessor_truth'],caps)
    assert t['old_points']==6
    if p is None:
        assert t['result']=='refuse' and not t['new_points'] and not t['wall'];return
    learned=make(row['bootstrap'],caps,p)
    utc={caps[0],caps[1]-1}|{a+d for g in (old,truth,learned) for a,b,c in g[1:] for d in (-1,0)}
    assert t['new_points']==[[x,at(learned,x),at(truth,x)] for x in sorted(utc)]
    cuts=set()
    for g in (old,truth,learned):
        for (_,a,lo),(_,_,hi) in zip(g,g[1:]):
            u,v=sorted((lo,hi))
            cuts.update(a+k for k in (u-1,u,(u+v)//2,v-1,v))
    assert t['wall']==[[w,inverse(learned,w),inverse(truth,w)] for w in sorted(cuts)]
    assert t['result']==('pass' if all(a==b for _,a,b in t['new_points']+t['wall']) else 'wrong')
seen=set();spend=Counter();summary={}
for row in r['rows']:
    arm=row['arm']; pair=(arm,row['case'])
    assert pair not in seen
    seen.add(pair)
    m=row['bootstrap']; b=bounds(row['year'])
    assert m['version']=='2025c' and row['score']['assessor_truth']['version']=='2026a'
    assert sha256(canon(m)).hexdigest()==row['node_sha256']
    assert len(canon(m))==row['snapshot_bytes']
    a=-3600,0,3600
    cand=list(product(a,repeat=2)) if arm=='independent' else [(x,x) for x in a]
    first=m['edges'][0][0]
    menu={first-3600,first} if not row['limited'] else {first-3600}
    ops=[];score_calls=packet=0
    trace=row['trace']; truth=make(row['score']['assessor_truth'],b)
    while len(cand)>1 and menu:
        scores=[]
        for atime in menu:
            predictions=[at(make(m,b,g),atime) for g in cand]
            partitions=Counter(predictions)
            score_calls+=len(predictions)
            distinguish=(len(predictions)**2-sum(x*x for x in partitions.values()))//2
            if distinguish:scores.append((-distinguish,atime))
        if not scores:break
        _,t=min(scores); menu.remove(t)
        label=at(truth,t); reply={'ok':True,'offset':label}
        packet+=len(canon(reply))+1
        spend[arm]+=1
        assert trace[len(ops)]==[{'op':'query','t':t},reply,spend[arm]]
        assert spend[arm]<=10
        cand=[g for g in cand if at(make(m,b,g),t)==label]
        ops.append([t,len(cand)])
    p=list(cand[0]) if len(cand)==1 else None
    assert row['spent']==len(ops) and row['receipts_bytes']==packet and len(trace)==1+len(ops)
    assert trace[-1]==[dict(op='commit',program=p,remaining=[list(x) for x in cand],score_calls=score_calls,trace=ops),None,spend[arm]]
    check_score(row,p)
    s=row['score']
    summary.setdefault(arm,Counter()).update({s['result']:1,'paid':len(ops),'old_points':s['old_points'],
                 'utc_points':len(s['new_points']),'wall_points':len(s['wall']),
                 'bootstrap_bytes':row['snapshot_bytes'],'receipt_bytes':packet,'probe_scores':score_calls})
assert seen==set(product(('shift','exact','independent'),('md24','md25','old21','athens','restricted')))
print(json.dumps({'rows':len(seen),'arms':summary},indent=2,sort_keys=True))
