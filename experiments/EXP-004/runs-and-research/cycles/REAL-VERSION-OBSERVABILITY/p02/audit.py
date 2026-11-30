from collections import Counter
from hashlib import sha256
from itertools import product
import json,sys
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(x):return sha256(enc(x)).hexdigest()
def intervals(parts):
    tree=[]
    for a,b,v,events in parts:
        knots=[[a,v],*events,[b,None]]
        tree.extend((lo,hi,off) for (lo,off),(hi,_) in zip(knots,knots[1:]))
    assert all(a<b for a,b,_ in tree)
    assert all(b==c for (_,b,_),(c,_,_) in zip(tree,tree[1:]))
    return tree
def at(tree,t):
    matches=[v for a,b,v in tree if a<=t<b]; assert len(matches)==1
    return matches[0]
def inverse(tree,w):return sorted(w-v for a,b,v in tree if a+v<=w<b+v)
def rescore(assess,old,new,prog):
    o,n=intervals(old),intervals(new)
    lo,hi=o[0][0],o[-1][1]
    def guards(trees):
        return {t for rows in trees for a,b,_ in rows for t in (a,b)}
    def offsets(trees):
        return {v for rows in trees for _,_,v in rows}
    points=lambda knots:sorted({t+d for t in knots for d in (-1,0) if lo<=t+d<hi})
    assert assess['old_checks']==len(points(guards([o])))
    if prog is None:
        assert assess==dict(outcome='refuse',old_checks=assess['old_checks'],utc=[],wall=[],old_calls=0)
        return
    fit=intervals([old[x] if style=='old' else x for style,x in prog])
    groups=[o,n,fit]
    cuts,offs=guards(groups),offsets(groups)
    utc=[[t,at(fit,t),at(n,t)] for t in points(cuts)]
    walls={t+a+k for t in cuts if lo+86400<t<hi-86400 for a in offs for k in (-1,0,1)}
    wall=[[w,inverse(fit,w),inverse(n,w)] for w in sorted(walls)]
    def is_reused(t):
        return next(prog[i][0]=='old' for i,(a,b,_,_) in enumerate(old) if a<=t<b)
    calls=sum(is_reused(t) for t,_,_ in utc)+sum(is_reused(w-o) for w in walls for o in offs)
    assert assess==dict(outcome='wrong' if any(p!=q for _,p,q in utc+wall) else 'pass',
                        old_checks=assess['old_checks'],utc=utc,wall=wall,old_calls=calls)
rows=json.load(open(sys.argv[1]))['rows']; ledger={}; totals={}; seen=set()
for r in rows:
    arm,c=r['arm'],r['case']
    assert (arm,c) not in seen
    seen.add((arm,c))
    manifest,fragments=ledger.get(arm,(0,0))
    manifest+=1
    s,new,scope=r['bootstrap'],r['new_assessment_parts'],r['scope'];old=s['parts']
    trace=r['trace']
    diff=[i for i,(o,n) in enumerate(zip(old,new)) if h(o)!=h(n)]
    assert r['bootstrap_sha256']==h(s) and r['bootstrap_bytes']==len(enc(s))
    assert trace[0]==[{'op':'manifest'},{'scope':scope,'digests':list(map(h,new))},manifest,fragments]
    assert manifest<=5
    prog=None; reason='committed'
    if arm=='blind':
        prog=[['old',i] for i in range(4)]
    elif arm=='reload' or len(diff)>1:
        reason='budget'
    else:
        if diff:
            i,=diff; fragments+=1
            if c=='missing':
                got={'ok':False};reason='missing'
            elif c=='stale':
                got={'ok':True,'scope':s['scope'],'index':i,'part':old[i]};reason='binding'
            else:
                got={'ok':True,'scope':scope,'index':i,'part':new[i]}
            assert trace[1]==[{'op':'fragment','index':i},got,manifest,fragments]
        if reason=='committed':
            prog=[['old',i] if i not in diff and arm=='ref' else ['literal',n] for i,n in enumerate(new)]
    assert trace[-1]==[{'op':'commit','parts':prog,'reason':reason,'different':diff},None,manifest,fragments]
    assert len(trace)==2+int(trace[1][0]['op']=='fragment') and fragments<=5
    size=sum(len(enc(q)+enc(reply))+2 for q,reply,_,_ in trace if reply is not None)
    assert r['wire_bytes']==size
    rescore(r['score'],old,new,prog)
    change=int(bool(diff))
    totals.setdefault(arm,Counter()).update({r['score']['outcome']:1,'paid_fragments':len(trace)-2,
        'paid_manifests':1,'wire_bytes':size,'old_refs_in_final':r['score']['old_calls'],
        'changed_pass':int(change and r['score']['outcome']=='pass'),'old_checks':r['score']['old_checks'],
        'wrong_utc_probes':sum(p!=q for _,p,q in r['score']['utc']),
        'wrong_wall_probes':sum(p!=q for _,p,q in r['score']['wall'])})
    ledger[arm]=(manifest,fragments)
assert seen==set(product(('ref','incremental','blind','reload'),('tehran','tokyo','asuncion','missing','stale')))
print(json.dumps({'rows':len(seen),'arms':totals},indent=2,sort_keys=True))
