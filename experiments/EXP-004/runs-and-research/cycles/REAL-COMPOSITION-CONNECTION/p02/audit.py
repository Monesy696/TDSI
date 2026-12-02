import hashlib,json,sys
from datetime import date
from collections import Counter,defaultdict
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p00'))
import check
rec=json.load(open(sys.argv[2]))
DATES=[f'2026-12-{d:02}' for d in range(7,13)]
TRAIN=['2026-11-21','2026-11-22','2026-11-24']
check.DAYS=[d.replace('-','') for d in TRAIN+DATES]
_,trips,cal,ex,points,_,_=check.read(Path(sys.argv[1]))
scope=[check.HASH,'Red+Orange']
learned=rec['old']['model']
enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def id(s):return hashlib.sha256(('GT-P01/'+s).encode()).hexdigest()[:20]
def day(s):return f'{s[:4]}-{s[4:6]}-{s[6:]}'
def labels(d):
    k=d.replace('-','')
    w=date.fromisoformat(d).weekday()
    eligible={s for s,(a,b,m) in cal.items() if a<=k<=b and m[w]}
    for (s,t),value in ex.items():
        if t==k:
            if value==1:eligible.add(s)
            else:eligible.discard(s)
    return sorted(map(id,eligible))
def ref(d):
    w=date.fromisoformat(d).weekday()
    return learned[str(w if w>=5 else 0)]
assert rec['old_checks']==[[d,ref(d),labels(d)] for d in TRAIN]
assert all(ref(d)==labels(d) for d in TRAIN)
bytrip=defaultdict(list)
for p in points:bytrip[p[0]].append(p)
segments=defaultdict(list)
for t,rr in bytrip.items():
    route,svc=trips[t]
    for a in rr:
        for b in rr:
            if a[1]!=b[1] and a[2]<b[2] and a[5]==0 and b[6]==0 and a[3]<=b[4]:
                segments[(route,a[1],b[1])].append((a[3],b[4],t,id(svc)))
def compute(ids):
    ok=set(ids);out=[]
    for cut in rec['cutoffs']:
        for a,x,b,r,s in check.DIRS:
            n=0;best=None
            for p in segments[r,a,x]:
                if p[3] not in ok or p[0]<cut:continue
                for q in segments[s,x,b]:
                    if q[3] not in ok or q[0]<p[1]+300: continue
                    n+=1
                    z=(q[1],p[0],p[1],q[0],p[2],q[2])
                    if best is None or z<best:best=z
            out.append([n,list(best[:4]) if best else None])
    return out
R=[DATES[0],DATES[-1]]
raw=dict(ok=True,scope=scope,range=R,
         regular=sorted([id(k),day(a),day(b),list(m)] for k,(a,b,m) in cal.items() if day(a)<=R[1] and day(b)>=R[0]),
         exceptions=sorted([id(k),day(d),v] for (k,d),v in ex.items() if day(d) in DATES))
truth={d:labels(d) for d in DATES};target={d:compute(v) for d,v in truth.items()}
summary={};ledger=Counter();seen=set()
for row in rec['rows']:
    arm=row['req']['arm'];fault=row['fault'];has=arm in ('ref','ordinary'); normal=fault=='normal'
    assert (arm,fault) not in seen; seen.add((arm,fault))
    days=DATES if normal else DATES[:1] if fault=='missing' else DATES[-1:]
    assert row['req']==dict(arm=arm,range=R,scope=scope,dates=days)
    t=row['trace'];cost=0
    if has:
        msg={'op':'read','range':R}
        reply=raw if normal else {'ok':False} if fault=='missing' else {**raw,'scope':['0'*64,'Red+Orange']}
        ledger[arm]+=1;assert t[0]==[msg,reply,ledger[arm]]
        cost=len(enc(msg)+enc(reply))+2
    assert len(t)==1+has and row['bytes']==cost
    choices=[];checks=[]
    for d in days:
        s=truth[d]; p=None
        use=arm=='blind' or arm=='ref' and normal and ref(d)==s
        if use:
            choices.append([d,['ref',d]]);p=ref(d)
        elif has and normal:
            choices.append([d,['literal',s]]);p=s
        else:choices.append([d,None])
        y=compute(p) if p is not None else None;q=target[d]
        state='refuse' if y is None else 'pass' if y==q and p==s else 'wrong'
        checks.append(dict(day=d,profile=p,truth=s,pred=y,target=q,outcome=state,old_call=int(use)))
        summary.setdefault(arm,Counter()).update({state:1,'old_calls':int(use),
            'wrong_connection_cells':sum(a!=b for a,b in zip(y or q,q))})
    assert checks==row['records'] and t[-1]==[{'op':'commit','choices':choices},None,ledger[arm]]
    summary[arm].update({'bytes':cost,'paid_packets':int(has)})
assert len(seen)==12 and all(n==3 for n in ledger.values())
print(json.dumps(summary,indent=2,sort_keys=True))
