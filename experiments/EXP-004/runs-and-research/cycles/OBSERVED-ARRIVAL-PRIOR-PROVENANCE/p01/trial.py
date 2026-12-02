import hashlib,json,re,sys,urllib.request
from collections import defaultdict
from datetime import datetime,timedelta
from pathlib import Path
import packaging
from packaging.tags import Tag
from packaging.utils import parse_sdist_filename,parse_wheel_filename
from packaging.version import Version
from packaging.specifiers import SpecifierSet
PROJECTS=('numpy','pillow')
START='2024-01-01T00:00:00+00:00';CUT='2025-07-01T00:00:00+00:00';STOP='2026-01-01T00:00:00+00:00'
PROFILES={'win':['win_amd64'],'linux':['manylinux2014_x86_64']+[f'manylinux_2_{x}_x86_64' for x in range(17,29)]}
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def jd(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def save(path,x):Path(path).write_text(jd(x)+'\n')
def ver(n):
    try:return (parse_wheel_filename(n) if n.endswith('.whl') else parse_sdist_filename(n))[1]
    except ValueError:return None
def src(root):
    rows={};meta={}
    for p in PROJECTS:
        url=f'https://pypi.org/simple/{p}/'
        req=urllib.request.Request(url,headers={'Accept':'application/vnd.pypi.simple.v1+json','User-Agent':'TDSI-research-provenance-audit/1.0'})
        with urllib.request.urlopen(req,timeout=20) as response:
            raw=response.read(16*1024*1024+1);assert len(raw)<=16*1024*1024
            got=json.loads(raw);assert got['name'].lower()==p and response.status==200
            meta[p]=dict(url=url,time=response.headers.get('Date'),etag=response.headers.get('ETag'),
                serial=response.headers.get('X-PyPI-Last-Serial'),size=len(raw),files=len(got['files']),sha=hashlib.sha256(raw).hexdigest(),api=got['meta'])
        (root/(p+'.source.json')).write_bytes(raw)
        groups=defaultdict(list);unparsed=[];unknown=[]
        for f in got['files']:
            n=f['filename'];v=ver(n)
            if v is None:unparsed.append(n);continue
            if v.is_prerelease or v.is_devrelease or (p=='numpy' and v==Version('2.2.2')):continue
            stamp=f.get('upload-time')
            if not stamp:unknown.append([str(v),n])
            groups[str(v)].append([n,stamp,f.get('requires-python'),f.get('yanked'),f['hashes'].get('sha256'),f.get('size')])
        h=[];audit={}
        for v,fs in sorted(groups.items()):
            times=[dt(f[1]) for f in fs if f[1]]
            start=min(times) if times else None
            audit[v]=[start.isoformat() if start else None,len(fs),len(fs)-len(times)]
            if start and dt(START)<=start<dt(STOP):
                h.append(dict(release=v,t0=start.isoformat(),split='train' if start<dt(CUT) else 'test',files=sorted(fs)))
        rows[p]=h
        meta[p].update(rollup=audit,unparsed=sorted(unparsed),unknown=sorted(unknown))
    return dict(sources=meta,releases=rows)
def choose(r,q,end,exclude=False):
    tags={Tag('cp312','cp312',p) for p in PROFILES[q]}
    avail=[]
    for n,t,req,yanked,sha,size in r['files']:
        if not (t and sha and n.endswith('.whl')) or exclude and yanked:continue
        if not (re.fullmatch('[0-9a-f]{64}',sha) and (not req or SpecifierSet(req).contains('3.12.9'))):continue
        if not tags.intersection(parse_wheel_filename(n)[3]):continue
        stamp=dt(t)
        if end is None or stamp<=end:avail.append((stamp,n,sha))
    if avail:
        stamp,f,h=min(avail);return [f,h,stamp.isoformat()]
def main(x):
    rows=[];gate={k:{'on':0,'late':0,'absent':0} for k in ('train','test')}
    for p,rs in x['releases'].items():
        for r in sorted(rs,key=lambda r:r['t0']):
            t0=dt(r['t0'])
            for z in [f for f in r['files'] if f[1] is None]:assert z[0]
            out={}
            for horizon in (300,3600,None):
                clock=None if horizon is None else t0+timedelta(seconds=horizon)
                out[str(horizon)]={q:choose(r,q,clock) for q in PROFILES}
            full=all(out['None'].values())
            g='on' if all(out['300'].values()) else 'late' if full else 'absent'
            gate[r['split']][g]+=1
            rows.append(dict(project=p,release=r['release'],split=r['split'],t0=r['t0'],deadline=out,availability=g,
                without_current_yanks={q:choose(r,q,t0+timedelta(seconds=300),True) for q in PROFILES}))
    return dict(rows=rows,gate=gate,proceed=all(z['on']>=3 and z['late']>=3 for z in gate.values()),
                environment=dict(python=list(sys.version_info[:3]),packaging=packaging.__version__))
if __name__=='__main__':
    mode,receipt,output=sys.argv[1:4]
    path=Path(receipt)
    if mode=='acquire':
        a=src(path.parent);save(path,a)
    else:a=json.loads(path.read_text())
    save(output,main(a))
