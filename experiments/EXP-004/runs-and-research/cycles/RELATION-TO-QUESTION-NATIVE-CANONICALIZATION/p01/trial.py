import base64,hashlib,itertools,json,lzma,sys,unicodedata
from pathlib import Path
import idna
P=Path(__file__).resolve().parent;R=P.parents[2]
SHA='5c11d29195c0bc11cb9a700bf8e3e95f7a242b74ec59ec7c26a59448d8d28ce3'
DEVS=[('a','h'),('m','r')];HELD=[('j','k'),('s','t'),('zz','y'),('f','wv')]
def old():
    p=R/'cycles/COMPOSED-QUESTIONS-UNICODE-ORDER/p01/results/primary.json.xz.b64'
    b=lzma.decompress(base64.b64decode(p.read_bytes()));assert hashlib.sha256(b).hexdigest()==SHA
    u=json.loads(b);return [u['teach']['out']['tables'][k] for k in u['admitted'] if k!='k5']
def foldA(w):return w.translate(str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'))
def prior_pool():
    maps=old();pool=[]
    def ok(v):return 1<=len(v)<=3 and all(unicodedata.category(x).startswith('L') for x in v)
    stems=sorted({foldA(w) for t in maps for w in set(t)|set(t.values()) if ok(w)})
    alphabet=set(maps[0]);stems=[w for w in stems if set(w)<=alphabet]
    transformed=[{w:foldA(''.join(t[z] for z in w)) for w in stems} for t in maps]
    return stems,transformed
def menu(mode,S,T):
    work=0; pool={}
    if mode=='ordinary':
        for a,b in itertools.combinations(S,2):
            n=sum(t[a]==t[b] for t in T);work+=len(T)
            if n:pool[a,b]=n
    elif mode=='ordinary-sort':
        for th in T:
            ordered=sorted(S,key=th.__getitem__);work+=len(S)
            for _,xs in itertools.groupby(ordered,key=th.__getitem__):
                for a,b in itertools.combinations(xs,2):
                    pair=tuple(sorted((a,b)));pool[pair]=pool.get(pair,0)+1;work+=1
    elif mode!='withheld':
        for table in T:
            buckets={}
            for w in S:buckets.setdefault(table[w],[]).append(w);work+=1
            for xs in buckets.values():
                for p in itertools.combinations(xs,2):pool[p]=pool.get(p,0)+1;work+=1
    return pool,work
def native(s,profile):
    try:
        raw=s.encode('idna') if profile==0 else idna.encode(s,uts46=(profile==1),std3_rules=True)
        return raw.decode('ascii').lower()
    except UnicodeError:return None
def compare(pair,frame):
    l,r=frame; a,b=pair
    return [[native(l+a+r,i),native(l+b+r,i)] for i in range(3)]
def values(receipt):return [None if None in r else r[0]==r[1] for r in receipt]
def rank(item):
    (a,b),v=item
    rare=min((ord(c) for c in a+b if ord(c)>127),default=0)
    return (-v,rare,a,b)
def choose(pool,mode):
    items=list(pool.items())
    key=(lambda x:x[0]) if mode=='fixed' else rank
    return [p for same in (False,True)
        for p,n in sorted((k for k in items if (len(k[0][0])==len(k[0][1]))==same),key=key)[:6]]
def main(root):
    S,T=prior_pool();out={};all_pairs=set()
    for mode in ('indexed','ordinary','ordinary-sort','fixed','withheld'):
        p,work=menu(mode,S,T);chosen=choose(p,mode);raw=[];goals=[]
        for pair in chosen:
            native_receipts=[compare(pair,x) for x in DEVS]
            vv=list(map(values,native_receipts));raw.append([pair,native_receipts])
            if vv[0]!=vv[1]:continue
            for i,j in itertools.combinations(range(3),2):
                a,b=vv[0][i],vv[0][j]
                if a is not None and b is not None and a!=b:goals.append([pair,[i,j],[a,b]])
        assert 12*len(raw)<=144
        for g in goals:all_pairs.add(tuple(g[0]))
        snap=Path(root)/f'{mode}.json';snap.write_text(json.dumps(goals,ensure_ascii=True,sort_keys=True))
        origin=json.loads(snap.read_text())
        def invoke(goal,frame,epoch):
            if tuple(frame) not in HELD or epoch!='this':return None
            return next((a[2] for a in origin if a[:2]==goal),None)
        preds=[[g,[invoke(g[:2],f,'this') for f in HELD]] for g in origin]
        guards=[invoke([['x','q'],[0,2]],HELD[0],'this'),invoke(origin[0][:2] if origin else [],HELD[0],'stale'),
                invoke(origin[0][:2] if origin else [],('',''),'this')]
        out[mode]=dict(scopes=len(p),work=work,chosen=chosen,observations=raw,goals=goals,predictions=preds,guards=guards,
                       snapshot_bytes=snap.stat().st_size,receipt_bytes=sum(len(json.dumps(x,ensure_ascii=True)) for x in raw))
    # New held-frame truth is never read while proposing, buying, or invoking.
    terminal=[[p,[compare(p,f) for f in HELD]] for p in sorted(all_pairs)]
    return dict(source=SHA,stdlib=list(sys.version_info[:3]),idna=idna.__version__,scalars=len(S),arms=out,terminal=terminal)
if __name__=='__main__':
    import tempfile
    assert idna.__version__=='3.18'
    with tempfile.TemporaryDirectory() as t:print(json.dumps(main(t),sort_keys=True,separators=(',',':')))
