import hashlib,json,re,sys
from datetime import date,timedelta
from pathlib import Path
raw,derived=[json.loads(Path(p).read_text()) for p in sys.argv[1:3]]
P=Path(sys.argv[3]) if len(sys.argv)>3 else None
PKG=('rustc','cargo','rust-std','rustfmt-preview','miri-preview')
assert len(raw)==14
def verify(k,r):
    if P and r['manifest']['bytes'] and (P/(k+'.toml')).is_file():
        t=(P/(k+'.toml')).read_bytes()
        assert len(t)==r['manifest']['bytes'] and hashlib.sha256(t).hexdigest()==r['manifest']['sha']
        if r['verified']:
            s=(P/(k+'.sha256')).read_bytes()
            assert hashlib.sha256(s).hexdigest()==r['checksum']['sha']
            assert s.decode().split()[0]==hashlib.sha256(t).hexdigest()
            # Narrow independent lexical match to the official flat sections we selected.
            text=t.decode()
            assert re.search(r'^date\s*=\s*["\']'+k+r'["\']',text,re.M)
            for k2 in PKG:
                q=re.search(r'^\[pkg\.'+re.escape(k2)+r'\.target\.["\']?x86_64-unknown-linux-gnu["\']?\]\s*$([\s\S]*?)(?=^\[|\Z)',text,re.M)
                selected={}
                if q:
                    for name,v in re.findall(r'^([a-z_]+)\s*=\s*([^\n]+)',q[1],re.M):
                        if name in {'available','xz_url','xz_hash'}:
                            v=v.strip().strip('"').strip("'")
                            selected[name]={'true':True,'false':False}.get(v,v)
                assert list(map(selected.get,('available','xz_url','xz_hash')))==r['rows'][k2]
    if not r['verified']:return 'U',None
    if False in [r['rows'][p][0] for p in PKG]:return 'I',None
    selected={}
    for p in PKG:
        a,u,h=r['rows'][p]
        if a is not True or not u or not h:return 'U',None
        if f'https://static.rust-lang.org/dist/{k}/'!=u[:len(f'https://static.rust-lang.org/dist/{k}/')] or u[-7:]!='.tar.xz':return 'U',None
        if len(h)!=64 or any(x not in '0123456789abcdef' for x in h):return 'U',None
        selected[p]=[u,h]
    return 'C',selected
q={x:verify(x,t) for x,t in raw.items()}
r=[]
for i,start in enumerate(('2025-06-02','2025-09-01')):
    ds=[(date.fromisoformat(start)+timedelta(days=k)).isoformat() for k in range(7)]
    trans=[];confirmed=0;unknown=0
    for j,d in enumerate(ds):
        label,_=q[d];v=derived['cohorts'][i]['daily'][d]
        assert v['status']==label
        elig=[]
        for dd in ds[max(j-2,0):j+1]:
            if q[dd][0]=='C':elig.append(dd)
        pick=max(elig) if elig else None
        if pick and any(q[x][0]=='U' for x in ds if pick<x<=d):pick=None
        assert v['asof']==(dict(date=pick,artifacts=q[pick][1]) if pick else None)
        confirmed+=pick is not None
        unknown+=label=='U'
        if j and q[ds[j-1]][0]+label in ('CI','IC'): trans.append([ds[j-1],d,q[ds[j-1]][0]+label])
    assert derived['cohorts'][i]['changes']==trans
    gate={z[2] for z in trans}=={'CI','IC'}
    assert gate==derived['cohorts'][i]['pass_gate']
    r.append(dict(status=''.join(q[d][0] for d in ds),gate=gate,confirmed=confirmed,unknown=unknown,transitions=trans))
assert derived['progress']==all(x['gate'] for x in r)
print(json.dumps(dict(cohorts=r,progress=derived['progress'],exact_outputs=sum(x['confirmed'] for x in r),
  issued_gets=derived['get_count'],transport_manifest={str(r['manifest']['http']):sum(1 for v in raw.values() if v['manifest']['http']==r['manifest']['http']) for r in raw.values()},
  observed_bytes=derived['body_bytes']),indent=2,sort_keys=True))
