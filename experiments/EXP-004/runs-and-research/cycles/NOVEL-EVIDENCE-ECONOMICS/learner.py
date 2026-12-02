import functools,itertools,json,sys
from fractions import Fraction
from pathlib import Path
ALL=('ac','bd','i','j','k')
def count(h):return sum(set(k)<=set(h) for k in ALL)
def ray(x):return (3*x+7)%101
def rx():return json.loads(sys.stdin.readline())
def tx(x):print(json.dumps(x,separators=(',',':'),sort_keys=True),flush=True)
r=rx()
s=json.loads(Path('snapshot.json').read_text())
if r['mode']=='terminal':
    out=[]
    for c,x in r['qs']:
        if c=='O':out.append(ray(x));continue
        keys={'A':'ac','B':'bd','I':'i','J':'j','K':'k'}[c]
        if not all(k in s['have'] for k in keys):out.append(None);continue
        a,b=[int(f,16) for k in keys for f in s['have'][k]['fields']]
        out.append((a*ray(x)+b)%101)
    tx(dict(out=out))
else:
    h=s['have']; hist=s['menus']; bytes_left=s['left']
    prices=r['prices']; fx=r['forecasts']; step=r['stage']; offered=r['menu']; hist.append(offered)
    ids=tuple(i for i,m in enumerate(fx) if m[:step+1]==hist)
    assert ids and s['verified']==[3,7,101]
    inspected=[0]
    @functools.lru_cache(None)
    def plan(t,holds,b,room,slots,menu,worlds):
        best=None; mode=r['arm']
        for n in range(min(slots,len(menu))+1):
            for sub in itertools.combinations(menu,n):
                p=sum(prices[x] for x in sub)
                if p>min(room,b):continue
                inspected[0]+=1
                next_h=''.join(sorted(set(holds)|set(sub)))
                future={}
                if t==2:future={i:count(next_h) for i in worlds}
                else:
                    buckets={}
                    for i in worlds:buckets.setdefault(tuple(fx[i][t+1]),[]).append(i)
                    for k,ids0 in sorted(buckets.items()):
                        _q,z=plan(t+1,next_h,b-p,380,2,k,tuple(ids0));future.update(z)
                obj=(sum(future.values()),) if mode=='bayes' else (min(future.values()),sum(future.values()))
                obj+=(-p,-n)
                if best is None or obj>best[0]:best=(obj,sub,future)
        return best[1:]
    spent=0; attempts=0; bought=[]; expired=[]
    for i in range(2):
        available=tuple(x for x in offered if x not in bought and prices[x]<=min(bytes_left,380-spent))
        if not available:break
        selected=None
        if r['arm'] in ('bayes','robust'):
            # Include unavailable-by-budget choices in the shared forecast only, not current action menu.
            sub,_values=plan(step,''.join(sorted(h)),bytes_left,380-spent,2-i,available,ids)
            if sub:selected=sub[0]
        else:
            ranks=[]
            for x in available:
                g=next(z for z in ALL if x in z)
                missing=set(g)-set(h)-{x}
                alive=0
                for w in ids:
                    future={p for phase in fx[w][step+1:] for p in phase}|set(available)
                    alive+=missing<=future and sum(prices[a] for a in missing)+prices[x]<=bytes_left
                if alive:
                    special=not bought and step==0 and r['arm']=='reserve' and x in 'ab' and prices[x]<=s['cap']//4
                    ranks.append((int(special),Fraction(alive,len(ids)*(prices[x]+sum(prices[v] for v in missing))),not missing,x))
            if ranks:selected=max(ranks)[-1]
        if selected is None:break
        tx(dict(buy=selected)); rep=rx();bought.append(selected);attempts+=1
        b=prices[selected];spent+=b;bytes_left-=b
        if rep['version']!='v1':expired.append(selected);continue
        assert rep['key']==selected and all(y==ray(x) for x,y in rep['anchors'])
        h[selected]=rep
    s['left']=bytes_left;s['expired']+=expired
    tx(dict(commit=s,attempts=attempts,lookahead_states=inspected[0]))
