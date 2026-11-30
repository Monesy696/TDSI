"""Independent receipts, terminal arithmetic, forecast DP objective certification."""
import collections,functools,hashlib,itertools,json,sqlite3,sys
b=open(sys.argv[1],'rb').read(); r=json.loads(b)
groups={'A':set('ac'),'B':set('bd'),'I':{'i'},'J':{'j'},'K':{'k'}}
c0={'A':(37,69),'B':(43,13),'I':(29,19),'J':(71,83),'K':(23,31),'O':(1,0)}
limit=380
wire=lambda x:len(json.dumps(x,sort_keys=True,separators=(',',':')).encode())+1
db=sqlite3.connect(':memory:')
p=r['prices']; fx=r['forecast']; y=[]
for k,x in r['questions']:
    a,z=c0[k]
    y.append(db.execute('select (?*((3*?+7)%101)+?)%101',(a,x,z)).fetchone()[0])
assert y==r['terminal']
table=collections.defaultdict(list)
@functools.lru_cache(None)
def oracle(t,credits,holds,worlds,criterion):
    upcoming=collections.defaultdict(list)
    for w in worlds:
        upcoming[tuple(fx[w][t])].append(w)
    out={}
    for menu, members in upcoming.items():
        best=None
        for take in itertools.product([0,1],repeat=len(menu)):
            keys=[k for k,e in zip(menu,take) if e]
            cost=sum(p[k] for k in keys)
            if sum(take)>2 or cost>min(limit,credits):continue
            available=frozenset(holds)|set(keys)
            if t==2:future={w:sum(s<=available for s in groups.values()) for w in members}
            else:future=oracle(t+1,credits-cost,''.join(sorted(available)),tuple(members),criterion)
            vals=list(future.values())
            value=sum(vals) if criterion=='bayes' else min(vals)
            if best is None or value>best[0]:best=(value,future)
        out.update(best[1])
    return out
for row in r['rows']:
    money=row['cap']; have={}; failed=0
    w=['A','B','AB','none','stale'].index(row['world']); expected=fx[min(w,2) if w==4 else w]
    assert [s['menu'] for s in row['stages']]==expected
    for stage in row['stages']:
        spent=0; seen=set()
        for t in stage['transactions']:
            k=t['req']['buy'];u=t['rep'];assert k in stage['menu'] and u['key']==k and k not in seen
            seen.add(k);c=wire(t['req'])+wire(u);assert c==t['wire']==p[k]
            assert all(db.execute('select (3*?+7)%101',(n,)).fetchone()[0]==v for n,v in u['anchors'])
            spent+=c
            if u['version']=='v1':have[k]=u
            else:assert w==4 and k=='c';failed+=1
        assert len(seen)<=2 and spent<=min(limit,money)
        money-=spent
    assert row['bytes_paid']==row['cap']-money and row['expired']==failed
    scores={k:True for k in 'OABIJK'}
    for (k,x),out,y0 in zip(r['questions'],row['output'],y,strict=True):
        eligible=k=='O' or groups[k]<=set(have)
        assert out==(y0 if eligible else None)
        scores[k]&=out==y0
    assert row['terminal_contracts']==scores and row['wrong']==0
    assert row['net']==sum(scores.values())-1 and row['refused']==row['output'].count(None)
    table[row['cap'],row['arm']].append((w,row['net'],row['bytes_paid'],failed))
agg={}
for (cap,arm), rows in sorted(table.items()):
    assert len(rows)==5
    vals=[a for w,a,_c,_f in rows if w<4]
    optimum=oracle(0,cap,'',(0,1,2,3),'bayes')
    maximin=oracle(0,cap,'',(0,1,2,3),'robust')
    assert sum(vals)<=sum(optimum.values()) and min(vals)<=min(maximin.values())
    if arm=='bayes':assert sum(vals)==sum(optimum.values())
    if arm=='robust':assert min(vals)==min(maximin.values())
    perfect=[next(iter(oracle(0,cap,'',(w,),'bayes').values())) for w in range(4)]
    assert all(a<=m for a,m in zip(vals,perfect))
    agg[f'{cap}/{arm}']=dict(nominal=vals,sum=sum(vals),worst=min(vals),stale=rows[-1][1],bytes=[c for _,_,c,_ in rows],expired=rows[-1][3],perfect=perfect)
print(json.dumps(dict(status='PASS',raw_sha256=hashlib.sha256(b).hexdigest(),aggregate=agg),sort_keys=True,indent=2))
