import base64,hashlib,itertools,json,lzma,sqlite3,sys
from pathlib import Path
r=Path(__file__).resolve().parents[2]
prior=r/'cycles/COMPOSED-QUESTIONS-UNICODE-ORDER/p01/results/primary.json.xz.b64'
b=lzma.decompress(base64.b64decode(prior.read_bytes()))
d=json.loads(Path(sys.argv[1]).read_text())
assert hashlib.sha256(b).hexdigest()==d['prior']
p=json.loads(b)
donors=[{c:c for c in p['alphabet']}]+[p['teach']['out']['tables'][k] for k in sorted(p['admitted'])]
maps={}
dev=sorted(set(p['alphabet'])-set(d['sealed']))
def compute(h,pair):
    n,i,j=h
    def apply(w):
        return ''.join(donors[i if len(c.encode('utf-8'))<=n else j][c] for c in w)
    return int(apply(pair[0])==apply(pair[1]))
def universe(global_only):
    hs=[];keys=set();pool=set()
    for n,i,j in itertools.product(range(4),range(len(donors)),range(len(donors))):
        if global_only and (n or i!=j):continue
        img={c:donors[i if len(c.encode('utf-8'))<=n else j][c] for c in sorted(p['alphabet'])}
        k=tuple(img.values())
        if k in keys:continue
        keys.add(k);hs.append([n,i,j])
        keyed={}
        for c in dev:
            out=img[c];keyed.setdefault(out,[]).append(c)
            if 1<len(out)<=3 and set(out)<=set(dev):pool.add(tuple(sorted([c,out])))
        for xs in keyed.values():pool.update(itertools.combinations(xs,2))
    return hs,pool
def native(conn,c,a,b):
    return conn.execute(f'SELECT CASE WHEN (CAST(? AS TEXT) COLLATE {c}) = CAST(? AS TEXT) THEN 1 ELSE 0 END',[a,b]).fetchone()[0]
c=sqlite3.connect(':memory:');tags=dict(w0='BINARY',w1='NOCASE',w2='RTRIM')
for e,y in d['truth'].items():assert y==[native(c,tags[e],*pair) for pair in d['terms']]
assert len(d['terms'])==24 and len({tuple(q) for q in d['terms']})==24
unit={False:universe(False),True:universe(True)}
res={}
for arm,worlds in d['runs'].items():
    z={}
    for epoch,x in worlds.items():
        s=x['state']; trace=x['trace']; hs,pool=unit[arm=='global']
        if trace:
            assert s['candidate_count']==len(hs) and s['pool_count']==len(pool)
            left=sorted(pool)
            work=len(hs)*len(pool)
            for k,(pair,y) in enumerate(trace):
                assert list(pair) not in d['terms']
                if k==0:assert pair==['T#','T# ']
                else:
                    pair=tuple(pair);assert pair in left
                    if arm!='fixed':
                        score=lambda w:sum(compute(h,w) for h in hs)
                        counts=[score(w) for w in left]
                        work+=len(left)*len(hs)
                        winner=min(range(len(left)),key=lambda i:max(counts[i],len(hs)-counts[i]))
                        assert pair==left[winner]
                    else:assert pair==left[0]
                    left.remove(pair)
                assert y==native(c,tags[epoch],*pair)
                hs=[h for h in hs if compute(h,pair)==y]
                assert s['trace'][k]==[list(pair),y,len(hs)]
            assert hs==s['rules']
            # Worker also counts a final scan proving no distinguishing pair remains.
            assert s['work']>=work
        truths=d['truth'][epoch];p0=x['predictions'][:-3];assert x['predictions'][-3:]==[None]*3
        if arm!='source':
            ss=s['rules'] if s['epoch']==epoch or arm=='blind' else []
            val=[{compute(h,term) for h in ss} for term in d['terms']]
            assert p0==[next(iter(z)) if len(z)==1 else None for z in val]
        z[epoch]=dict(correct=sum(a==b for a,b in zip(p0,truths)),
            wrong=sum(a is not None and a!=b for a,b in zip(p0,truths)),refused=p0.count(None),
            purchases=len(trace),pairs=trace,pool=s['pool_count'],candidates=s['candidate_count'],survivors=s['rules'],
            work=s['work'],wire=x['wire'])
    res[arm]=z
print(json.dumps(dict(arms=res,independent_sqlite=sqlite3.sqlite_version,
    heldout=len(d['terms']),scalars=len(p['alphabet']),independent_native_calls=sum(len(z['trace']) for a in d['runs'].values() for z in a.values())+3*len(d['terms'])),sort_keys=True,indent=2))
