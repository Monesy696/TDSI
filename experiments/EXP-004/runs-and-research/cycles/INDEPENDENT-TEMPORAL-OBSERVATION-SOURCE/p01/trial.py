from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
import hashlib,json,re,sys,tomllib,urllib.request,urllib.error
from pathlib import Path
H='x86_64-unknown-linux-gnu'; C=('rustc','cargo','rust-std','rustfmt-preview','miri-preview')
DATES=[[str(date.fromisoformat(w)+timedelta(days=i)) for i in range(7)] for w in ('2025-06-02','2025-09-01')]
def js(v):return json.dumps(v,sort_keys=True,separators=(',',':'))
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,limit):
    req=urllib.request.Request(url,headers={'User-Agent':'TDSI-research-dated-provenance/1.0'})
    try:
        with urllib.request.urlopen(req,timeout=12) as r:
            b=r.read(limit+1)
            return dict(http=r.status,bytes=len(b),date=r.headers.get('Date'),etag=r.headers.get('ETag'),
                last_modified=r.headers.get('Last-Modified'),sha=sha(b)),b if len(b)<=limit else None
    except urllib.error.HTTPError as e:return dict(http=e.code,bytes=0,kind='http-error'),None
    except (OSError,ValueError) as e:return dict(http=None,bytes=0,kind=type(e).__name__),None
def collect(d,r):
    base=f'https://static.rust-lang.org/dist/{d}/channel-rust-nightly.toml'
    m,b=get(base,2**21)
    info=dict(url=base,manifest=m,checksum=None,checksum_text=None,rows={},version=None,verified=False,reason='manifest-not-observed')
    if b is None:return info
    (r/(d+'.toml')).write_bytes(b)
    z,t=get(base+'.sha256',4096);info['checksum']=z
    if t is None: info['reason']='checksum-not-observed';return info
    (r/(d+'.sha256')).write_bytes(t)
    want=t.decode(errors='replace').strip()
    info['checksum_text']=want
    if not re.match('^[a-f0-9]{64}(?: |$)',want) or want.split()[0]!=sha(b):
        info['reason']='checksum-mismatch';return info
    try:doc=tomllib.loads(b.decode())
    except (ValueError,UnicodeError):info['reason']='parse';return info
    info['version']=doc.get('manifest-version');info['declared_date']=doc.get('date')
    if (info['version'],info['declared_date'])!=('2',d):info['reason']='wrong-version-or-date';return info
    info['verified']=True;info['reason']=None
    for p in C:
        target=doc.get('pkg',{}).get(p,{}).get('target',{}).get(H,{})
        info['rows'][p]=[target.get('available'),target.get('xz_url'),target.get('xz_hash')]
    return info
def classify(d,receipt):
    if not receipt['verified']:return 'U',None
    values=receipt['rows']
    if any(values[p][0] is False for p in C):return 'I',None
    if not all(a is True and isinstance(u,str) and u.startswith(f'https://static.rust-lang.org/dist/{d}/') and u.endswith('.tar.xz') and isinstance(h,str) and re.fullmatch('[0-9a-f]{64}',h) for a,u,h in values.values()):return 'U',None
    return 'C',{p:values[p][1:] for p in C}
def run(receipts):
    topics=[]
    for w in DATES:
        rec={};seen=[]
        for d in w:
            b,bundle=classify(d,receipts[d]);seen.append([d,b,bundle])
            choice=None
            for day,v,pkgs in seen[-3:][::-1]:
                if v=='U':break
                if v=='C':choice=dict(date=day,artifacts=pkgs);break
            rec[d]=dict(status=b,asof=choice)
        changes=[[a[0],b[0],a[1]+b[1]] for a,b in zip(seen,seen[1:]) if {a[1],b[1]}=={'C','I'}]
        topics.append(dict(daily=rec,changes=changes,pass_gate={x[2] for x in changes}=={'CI','IC'}))
    return dict(cohorts=topics,progress=all(x['pass_gate'] for x in topics),
         get_count=sum(1+(r['checksum'] is not None) for r in receipts.values()),
         body_bytes=sum(r['manifest']['bytes']+(r['checksum'] or {}).get('bytes',0) for r in receipts.values()))
def write(p,s):Path(p).write_text(js(s)+'\n')
if __name__=='__main__':
    mode,raw,out=sys.argv[1:]
    base=Path(raw)
    if mode=='acquire':
        d=[x for w in DATES for x in w]
        with ThreadPoolExecutor(max_workers=3) as ex:values=list(ex.map(lambda k:collect(k,base.parent),d))
        receipts=dict(zip(d,values));write(base,receipts)
    else:receipts=json.loads(base.read_text())
    write(out,run(receipts))
