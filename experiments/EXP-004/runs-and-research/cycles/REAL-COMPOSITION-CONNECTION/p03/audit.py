"""Independent reconstruction of receipts and direct non-SQL terminal checks."""
from collections import Counter
from pathlib import Path
import hashlib,json,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p00'))
import check as p
from source import records,DAYS,CUTS,DIR
p.DAYS=[d.replace('-','') for d in DAYS]
rec=json.load(open(sys.argv[2]))
enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
sha=lambda v:hashlib.sha256(v).hexdigest()
tag=lambda v:sha(('GT-P01/'+v).encode())[:20]
trips,cal,ex,pts,top=records(Path(sys.argv[1]),p,tag)
assert rec['topology_rows']=={k:len(v) for k,v in top.items()}
def active(d):
    t=d.replace('-','');w=p.biz(t)
    result={s for s,(lo,hi,mask) in cal.items() if lo<=t<=hi and mask[w]}
    for (s,dd),v in ex.items():
        if dd==t:
            (result.add if v==1 else result.discard)(s)
    return result
values={r.lower():{d:sorted(tag(s) for s in active(d) if s in {k for rr,k in trips.values() if rr==r}) for d in DAYS}
        for r in ('Blue','Orange')}
values['topology']=top
truth=[]; loops=bulk=0
for d in DAYS:
    ids=set(values['blue'][d]+values['orange'][d])
    for cut in CUTS:
        for i in (0,1):
            l=[x for x in top[str(2*i)] if x[1] in ids and x[2]>=cut]
            r=[x for x in top[str(2*i+1)] if x[1] in ids]
            loops+=len(l)*len(r);bulk+=len(l)+len(r)
            candidates=[(b[3],a[2],a[3],b[2],a[0],b[0]) for a in l for b in r if b[2]>=a[3]+300]
            truth.append([len(candidates),list(min(candidates)[:4]) if candidates else None])
assert truth==rec['truth'] and rec['old_checks']==[[d,8] for d in DAYS]
scope=[p.HASH,'Blue+Orange:State',DAYS]
totals={};ledger=Counter();seen=set()
for row in rec['rows']:
    r=row['request'];arm=r['arm'];fault=row['scenario']; valid=arm!='cold' and fault!='no_parent'
    assert (arm,fault) not in seen;seen.add((arm,fault))
    assert dict(arm=arm,scope=scope,days=DAYS,cutoffs=CUTS)==r
    assert row['snapshot_bytes']==len(enc({'scope':scope,'orange':values['orange'] if valid else None}))
    buys=[] if valid else ['orange']
    buys+=['blue']
    if valid and arm!='save' and fault!='no_blue': buys+=['topology']
    trace=[]
    for k in buys:
        msg={'op':'read','key':k}
        authority=['0'*64,*scope[1:]] if k=='topology' and fault=='stale_topology' else scope
        reply={'ok':False} if (k,fault) in [('topology','no_topology'),('blue','no_blue')] else dict(ok=True,key=k,scope=authority,values=values[k])
        raw=enc(reply);ledger[arm]+=1
        trace.append(dict(message=msg,receipt_sha256=sha(raw),wire=len(enc(msg))+len(raw)+2,
                          ok=reply['ok'],scope_match=reply.get('scope')==scope,paid=ledger[arm]))
    assert row['trace']==trace and len(trace)<=2 and ledger[arm]<=10
    passed=valid and arm in ('ref','ordinary') and fault=='normal'
    assert row['verdict']==('pass' if passed else 'refuse')
    want=dict(op='commit',results=truth if passed else None,old_local_calls=4 if passed else 0,old_recheck_available=True,
              inner_work_counter=(loops if arm=='ref' else bulk) if passed else 0)
    assert row['commit']==want
    m=totals.setdefault(arm,Counter())
    m.update({row['verdict']:1,'wire':sum(t['wire'] for t in trace),'paid':len(trace),'read_topology':int('topology' in buys),
              'old_local_calls':want['old_local_calls'],'new_cells':32*passed,'work':want['inner_work_counter']})
assert len(seen)==20
print(json.dumps({'arms':totals,'reachable_test_cells':sum(x[0]>0 for x in truth)},sort_keys=True,indent=2))
