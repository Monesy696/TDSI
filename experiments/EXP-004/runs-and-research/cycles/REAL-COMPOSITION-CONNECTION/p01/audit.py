"""Separate audit: reload an independently extracted source, non-SQL leg scan."""
import hashlib,json,sys
from datetime import date
from collections import Counter,defaultdict
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p00'))
from check import read,DIRS
import check
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
rec=json.load(open(sys.argv[2]))
train=['2026-11-21','2026-11-22','2026-11-24']
test=['2026-11-28','2026-11-29','2026-11-30','2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-11-26','2026-11-27']
cuts=[29400,56100,86100,87480]
assert rec['cutoffs']==cuts and rec['directions']==list(map(list,DIRS))
check.DAYS=[x.replace('-','') for x in train+test]
_,trips,cal,ex,points,_,missing=read(Path(sys.argv[1]))
assert missing==0
scope=rec['feed']
hashes={v:sha(('GT-P01/'+v).encode())[:20] for r,v in trips.values()}
def active(day):
    w=date.fromisoformat(day).weekday()
    d=day.replace('-','')
    ids={x for x,(lo,hi,week) in cal.items() if lo<=d<=hi and week[w]}
    for (svc,day),exc in ex.items():
        if day==d:
            if exc==1: ids.add(svc)
            else: ids.discard(svc)
    return sorted(hashes[s] for s in ids)
tr=defaultdict(list)
for row in points:tr[row[0]].append(row)
by_leg=defaultdict(list)
for trip,rs in tr.items():
    route,service=trips[trip]
    for a in rs:
        for b in rs:
            if a[1]!=b[1] and a[2]<b[2] and a[5]==0 and b[6]==0 and a[3]<=b[4]:
                by_leg[(route,a[1],b[1])].append((a[3],b[4],trip,hashes[service]))
def independent(tokens,cut,loc):
    a,x,b,r,s=loc
    yes=set(tokens)
    one=[v for v in by_leg[r,a,x] if v[-1] in yes and v[0]>=cut]
    two=[v for v in by_leg[s,x,b] if v[-1] in yes]
    count=0;best=None
    for dep,arr,tid,_ in one:
        for step,end,jid,_ in two:
            if step<arr+300:continue
            count+=1
            nextone=(end,dep,arr,step,tid,jid)
            if best is None or nextone<best:best=nextone
    return [count,list(best[:4]) if best else None]
truth={d:active(d) for d in train+test}
flag={d:any(d.replace('-','')==t for _,t in ex) for d in train+test}
def classof(d):
    w=date.fromisoformat(d).weekday()
    return str(w if w>=5 else 0)
metrics={}
for v in rec['rows']:
    arm=v['arm']
    trace=v['fit_trace']; assert len(trace)==4
    replies=[{'ok':True,'tokens':truth[d]} for d in train]
    assert trace[:3]==[[{'op':'query','date':d},rep,i] for i,(d,rep) in enumerate(zip(train,replies),1)]
    model={classof(d):truth[d] for d in train}
    if arm=='exact_date':model={d:truth[d] for d in train}
    elif arm=='ordinary':model={str(i):model[str(i if i>=5 else 0)] for i in range(7)}
    obj=dict(feed=scope,model=model,arm=arm)
    assert trace[-1]==[dict(op='commit',stored=obj),None,3]
    assert v['persistence_sha256']==sha(canon(obj)) and v['persistence_bytes']==len(canon(obj))<=16384
    size=sum(len(canon(rep))+1 for rep in replies);assert v['receipt_bytes']==size
    def pred(d,version):
        if version!=scope or flag[d] and arm!='unguarded':return None
        k=d if arm=='exact_date' else str(date.fromisoformat(d).weekday()) if arm=='ordinary' else classof(d)
        return model.get(k)
    for invocation,(version,days) in zip(v['invocations'],((scope,train),(scope,test),('0'*64,train[:1]))):
        assert invocation==[dict(phase='apply',arm=arm,feed=version,days=[[d,flag[d]] for d in days]),
                            [[d,pred(d,version)] for d in days]]
    assert v['old']==[[d,pred(d,scope),truth[d]] for d in train]
    m=Counter({'old_exact':sum(p==q for _,p,q in v['old']),'observations':3,'receipt_bytes':size,
               'compiled_bytes':len(canon(obj))})
    assert [r['day'] for r in v['assessment']]==test
    for r in v['assessment']:
        d=r['day']; p=pred(d,scope); q=truth[d]
        y=[independent(q,t,loc) for t in cuts for loc in DIRS]
        z=None if p is None else [independent(p,t,loc) for t in cuts for loc in DIRS]
        o='refuse' if p is None else 'pass' if p==q and y==z else 'wrong'
        assert r==dict(day=d,tokens=p,terminal_tokens=q,expected=y,computed=z,result=o)
        m.update({o:1,'flagged_days':int(flag[d]),'wrong_sets':int(p is not None and p!=q),
                  'wrong_connection_cells':sum(a!=b for a,b in zip(y,z or y))})
    metrics[arm]=m
assert set(metrics)=={'profile','ordinary','exact_date','unguarded'}
print(json.dumps(metrics,indent=2,sort_keys=True))
