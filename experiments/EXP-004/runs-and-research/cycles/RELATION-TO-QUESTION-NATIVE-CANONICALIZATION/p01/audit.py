import base64,encodings.idna,hashlib,itertools,json,lzma,sys,unicodedata
from pathlib import Path
import idna
d=json.loads(Path(sys.argv[1]).read_text())
R=Path(__file__).resolve().parents[3]
p=R/'cycles/COMPOSED-QUESTIONS-UNICODE-ORDER/p01/results/primary.json.xz.b64'
b=lzma.decompress(base64.b64decode(p.read_bytes()));assert hashlib.sha256(b).hexdigest()==d['source']
u=json.loads(b);m=[u['teach']['out']['tables'][k] for k in u['admitted'] if k!='k5']
def lower(z):return ''.join(chr(ord(c)+32) if 'A'<=c<='Z' else c for c in z)
stems=sorted({lower(s) for t in m for s in list(t)+list(t.values()) if 1<=len(s)<=3
              and all(unicodedata.category(c)[0]=='L' and c in m[0] for c in lower(s))})
assert len(stems)==d['scalars']
def tx(t,w):return lower(''.join(t[c] for c in w))
known=[{s:tx(t,s) for s in stems} for t in m]
pool={}
for x,y in itertools.combinations(stems,2):
    n=sum(t[x]==t[y] for t in known)
    if n:pool[x,y]=n
def measure(p,frame):
    a,b=frame
    def n(x,i):
        try:
            if i==0:return encodings.idna.ToASCII(x).decode('ascii').lower()
            if i==1:x=idna.uts46_remap(x,std3_rules=True)
            return idna.alabel(x).decode('ascii').lower()
        except UnicodeError:return None
    return [[n(a+p[0]+b,i),n(a+p[1]+b,i)] for i in range(3)]
def cmp(x):return [None if r[0] is None or r[1] is None else r[0]==r[1] for r in x]
HELD=[('j','k'),('s','t'),('zz','y'),('f','wv')]
DEVS=[('a','h'),('m','r')]
all_t={tuple(p):[measure(p,f) for f in HELD] for p,_ in d['terminal']}
assert all_t=={tuple(p):z for p,z in d['terminal']}
out={}
for n,a in d['arms'].items():
    if n=='withheld':assert a['scopes']==0 and not a['chosen'];chosen=[]
    else:
        assert a['scopes']==len(pool)
        rank=lambda p:(-pool[p],min((ord(c) for c in ''.join(p) if ord(c)>127),default=0),*p)
        chosen=[]
        for b0 in (False,True):
            points=[x for x in sorted(pool) if (len(x[0])==len(x[1]))==b0]
            chosen.extend(sorted(points,key=rank if n!='fixed' else tuple)[:6])
    assert list(map(list,chosen))==a['chosen']
    goals=[]
    for pair,raw in a['observations']:
        assert tuple(pair) in chosen
        check=[measure(pair,f) for f in DEVS];assert check==raw
        z1,z2=map(cmp,check)
        if z1==z2:
            for i,j in itertools.combinations(range(3),2):
                if None not in (z1[i],z1[j]) and z1[i]!=z1[j]:
                    goals.append([pair,[i,j],[z1[i],z1[j]]])
    assert a['goals']==goals and a['guards']==[None]*3
    exact=wrong=good=0
    assert [g for g,v in a['predictions']]==goals
    for g,pred in a['predictions']:
        p,(i,j),model=g
        y=[[z[i],z[j]] for z in map(cmp,all_t[tuple(p)])]
        assert pred==[model]*4
        score=sum(x==z for x,z in zip(pred,y));exact+=score;wrong+=4-score;good+=score==4
    out[n]=dict(proposed=len(goals),qualified=good,exact=exact,wrong=wrong,
         native_spent=12*len(a['observations']),proposal_work=a['work'],
         scopes=a['scopes'],receipt_bytes=a['receipt_bytes'],goals=goals)
print(json.dumps(dict(arms=out,full_matched_pool=len(pool),terminal_pairs=len(all_t),
    independent_version=list(sys.version_info[:3]),idna=idna.__version__),sort_keys=True,indent=2))
