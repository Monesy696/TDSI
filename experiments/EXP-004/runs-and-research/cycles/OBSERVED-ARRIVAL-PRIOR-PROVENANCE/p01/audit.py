import json,sys,hashlib,re
from datetime import datetime
from pathlib import Path
from pip import __version__ as pip_version
from pip._vendor.packaging.specifiers import SpecifierSet
from pip._vendor.packaging.utils import parse_wheel_filename,parse_sdist_filename
from pip._vendor.packaging.version import Version
from collections import defaultdict

a,b=[json.loads(Path(p).read_text()) for p in sys.argv[1:3]]
to_time=lambda s:datetime.fromisoformat(s)
if len(sys.argv)>3:
    source=Path(sys.argv[3])
    for project,z in sorted(a['sources'].items()):
        raw=(source/(project+'.source.json')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==z['sha'] and len(raw)==z['size']
        data=json.loads(raw);assert len(data['files'])==z['files']
        normal=defaultdict(list);unparsed=[];unknown=[]
        for d in data['files']:
            f=d['filename']
            try:v=(parse_wheel_filename(f) if f.endswith('.whl') else parse_sdist_filename(f))[1]
            except ValueError:unparsed.append(f);continue
            if v.is_prerelease or v.is_devrelease or (project=='numpy' and v==Version('2.2.2')):continue
            t=d.get('upload-time')
            if t is None:unknown.append([str(v),f])
            normal[str(v)].append([f,t,d.get('requires-python'),d.get('yanked'),d['hashes'].get('sha256'),d.get('size')])
        assert (sorted(unparsed),sorted(unknown))==(z['unparsed'],z['unknown'])
        roll={v:[min(to_time(y[1]) for y in files if y[1]).isoformat() if any(y[1] for y in files) else None,len(files),sum(y[1] is None for y in files)] for v,files in normal.items()}
        assert roll==z['rollup']
        expected={v:sorted(normal[v]) for v,(t,_,_) in roll.items() if t and '2024-01-01'<=t<'2026-01-01'}
        assert expected=={r['release']:r['files'] for r in a['releases'][project]}
def profile(n,kind):
    if not n.endswith('.whl'):return False
    tags=n[:-4].rsplit('-',3)[-3:]
    if len(tags)!=3:return False
    c,abi,ps=[v.split('.') for v in tags]
    if not ('cp312' in c and 'cp312' in abi):return False
    if kind=='win':return 'win_amd64' in ps
    for p in ps:
        if p=='manylinux2014_x86_64':return True
        m=re.fullmatch(r'manylinux_2_([0-9]+)_x86_64',p)
        if m and 17<=int(m.group(1))<=28:return True
    return False
def independent(files,t0,h,kind,without=False):
    for facility in sorted((z for z in files if z[1]),key=lambda f:(to_time(f[1]),f[0])):
        n,t,req,yanked,sha,_=facility
        if h is not None and (to_time(t)-t0).total_seconds()>h:break
        if without and yanked:continue
        if not (sha and re.fullmatch('[0-9a-f]{64}',sha) and profile(n,kind)):continue
        if req and not SpecifierSet(req).contains('3.12.9'):continue
        return [n,sha,to_time(t).isoformat()]
truth={(r['project'],r['release']):r for r in b['rows']}
assert len(truth)==len(b['rows'])
groups={k:{'on':0,'late':0,'absent':0} for k in ('train','test')}
projects={}
for p,rs in a['releases'].items():
    tally={k:{'on':0,'late':0,'absent':0} for k in ('train','test')};yanks=0;lag=[];later=0
    for q in rs:
        r=truth.pop((p,q['release']));t=to_time(r['t0'])
        assert t==min(to_time(z[1]) for z in q['files'] if z[1])
        assert r['split']==q['split']==('train' if r['t0']<'2025-07-01' else 'test')
        vals={str(h):{k:independent(q['files'],t,h,k) for k in ('win','linux')} for h in (300,3600,None)}
        assert vals==r['deadline']
        y={k:independent(q['files'],t,300,k,True) for k in ('win','linux')}
        assert r['without_current_yanks']==y
        if vals['300']!=y:yanks+=1
        expire='on' if all(vals['300'].values()) else 'late' if all(vals['None'].values()) else 'absent'
        assert expire==r['availability'];tally[r['split']][expire]+=1;groups[r['split']][expire]+=1
        if all(vals['None'].values()):lag.append(max((to_time(z[2])-t).total_seconds() for z in vals['None'].values()))
        if all(vals['3600'].values()):later+=1
    projects[p]=dict(split=tally,pair_delay_seconds=sorted(lag),without_current_yanks_changes=yanks,paired_within_3600=later,releases=len(rs))
assert not truth
assert b['gate']==groups and b['proceed']==all(x['on']>=3 and x['late']>=3 for x in groups.values())
print(json.dumps(dict(projects=projects,gate=groups,proceed=b['proceed'],
  authority_version=pip_version,source_bytes=sum(x['size'] for x in a['sources'].values()),
  extract_rows=sum(len(q['files']) for rs in a['releases'].values() for q in rs)),sort_keys=True,indent=2))
