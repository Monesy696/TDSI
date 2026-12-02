import collections,itertools,json,sys
from fractions import Fraction
from pathlib import Path
def rx():return json.loads(sys.stdin.readline())
def tx(o):print(json.dumps(o,sort_keys=True,separators=(',',':')),flush=True)
r=rx()
if r['mode']=='probe':
    tx(dict(buy=r['key']))
    assert rx()=={'status':'too_early'}
    tx({'denied':True})
elif r['mode']=='boot':
    tx(dict(save=dict(prior=r['data'],proof={},v=r['v'])))
else:
    s=json.loads(Path('snapshot.json').read_text())
    assert s['v']==r['v']
    if r['mode']=='adapt':
        for x in r['data']:
            assert x[0] not in {p[0] for p in s['prior']}
            s['prior'].append(x)
        prog={}
        for (a,aa),(b,bb) in zip(s['prior'],s['prior'][1:]):
            for t in sorted(set(aa)&set(bb)):
                prog['|'.join((a,b,t))]=[aa[t][2],bb[t][2]]
        s['prog']=prog
        tx(dict(save=s))
    elif r['mode']=='evidence':
        q=collections.Counter(k.rsplit('|',1)[1] for k,(a,b) in s['prog'].items() if a!=b)
        arm=r['arm']; prices=r['prices']; available=set(prices)
        left=r['budget']; limit=r['slots']; checks=0
        def chooser():
            ready=sorted(t for t in available if prices[t]<=left and q[t]>0)
            if not ready:return None,0
            if arm=='fixed':return ready[0],len(ready)
            if arm in ('gain','stale'):return max(ready,key=lambda k:(Fraction(q[k],prices[k]),q[k],-prices[k],k)),len(ready)
            best=((0,0),()); count=0
            for n in range(1,min(len(ready),limit)+1):
                for sub in itertools.combinations(ready,n):
                    c=sum(prices[k] for k in sub);count+=1
                    if c<=left:
                        score=(sum(q[k] for k in sub),-c)
                        if score>best[0]:best=score,sub
            return best[1][0] if best[1] else None,count
        while arm not in ('blind','unsafe') and limit>0:
            t,n=chooser();checks+=n
            if t is None:break
            available.remove(t)
            tx(dict(buy=t));rep=rx()
            limit-=1; left-=prices[t]
            if rep['v']!=s['v']:continue
            assert rep['key']==t
            winds=set()
            for line in rep['payload'].splitlines():
                a=[x.strip() for x in line.split(',')]
                assert a[:2]==['AL','08'] and a[4:6]==['BEST','0'] and a[3] in ('','0','00')
                assert a[2]==t[:13].replace('-','').replace('T','')
                winds.add(int(a[8]))
            assert len(winds)==1
            s['proof'][t]=winds.pop()
        s['arm']=arm
        tx(dict(save=s,checks=checks))
    else:
        p=s['prog']; h=dict(s['prior']); o=[]
        for k in r['tasks']:
            a,b=p[k]; t=k.rsplit('|',1)[1]
            if a==b:o.append(0)
            elif t in s['proof']:
                y=s['proof'][t]; w=abs(b-y)-abs(a-y);o.append((w>0)-(w<0))
            elif s['arm']=='unsafe':o.append(-1)
            else:o.append(None)
        tx(dict(out=o,old=[h[a][t] for a,t in r['old']]))
