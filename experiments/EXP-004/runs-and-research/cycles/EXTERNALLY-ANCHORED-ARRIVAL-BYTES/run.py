import collections,csv,datetime as dt,gzip,hashlib,io,json,sys
from pathlib import Path
UTC=dt.timezone.utc
C=[dt.datetime(2023,8,27,tzinfo=UTC)+dt.timedelta(hours=12*i) for i in range(11)]
LEAD=(12,24,36,48,60,72,96,120)
PINS={'aal082023.dat.gz':'e85d3d80d0cb565653c3644ba8853e3180aa582d894df8c316d06e5ed23ba07a',
      'bal082023.dat.gz':'d1d2e3e5184da176dceb0c8b27ce465a61849a29a41e8311b9ad8ed84505edc5'}
def stream(src,name):
    z=(src/name).read_bytes();assert hashlib.sha256(z).hexdigest()==PINS[name]
    with gzip.GzipFile(fileobj=io.BytesIO(z)) as f:
        for b in f:
            yield b,[x.strip() for x in next(csv.reader([b.decode('ascii')]))]
def coord(x):
    is_negative={'N':False,'E':False,'S':True,'W':True}
    return int(x[:-1])*(-1 if is_negative[x[-1]] else 1)
def iso(t):return t.strftime('%Y-%m-%dT%H:%MZ')
def parse(s):
    assert len(s)==10
    return dt.datetime.strptime(s,'%Y%m%d%H').replace(tzinfo=UTC)
def value(s):return [coord(s[6]),coord(s[7]),int(s[8])]
def build(src):
    final={};forecast={t:{} for t in C}
    cycle={t:dict(raw_bytes=0,raw_records=0) for t in C}
    for b,s in stream(src,'bal082023.dat.gz'):
        if s[:2]!=['AL','08'] or s[4]!='BEST' or s[3] not in ('','0','00') or s[5]!='0':continue
        a=parse(s[2]);v=value(s); assert final.setdefault(a,v)==v
    types=collections.Counter()
    for b,s in stream(src,'aal082023.dat.gz'):
        assert s[:2]==['AL','08'];types[s[4]]+=1
        if s[4]!='OFCL':continue
        init=parse(s[2]);h=int(s[5])
        if init not in forecast or h not in LEAD:continue
        day=init+dt.timedelta(hours=h);v=value(s)
        assert forecast[init].setdefault(day,v)==v
        cycle[init]['raw_bytes']+=len(b);cycle[init]['raw_records']+=1
    res=[]
    for c,q in forecast.items():
        labels=[]
        for val,j in sorted(q.items()):
            g=final.get(val)
            labels.append(dict(valid=iso(val),tau=int((val-c).total_seconds()/3600),forecast=j,final=g))
        res.append(dict(cycle=iso(c),**cycle[c],targets=labels))
    rev=[]
    for w,z in zip(C,C[1:]):
        for t in sorted(set(forecast[w])&set(forecast[z])&set(final)):
            g=final[t];a=forecast[w][t];b=forecast[z][t]
            rev.append(dict(old=iso(w),new=iso(z),valid=iso(t),a=a,b=b,truth=g,
                            wind_error_before=abs(a[2]-g[2]),wind_error_after=abs(b[2]-g[2])))
    counts=collections.Counter('improved' if v['wind_error_after']<v['wind_error_before'] else 'worse' if v['wind_error_after']>v['wind_error_before'] else 'equal' for v in rev)
    return dict(cycles=res,revisions=rev,counts=counts,best_points=len(final),tech_OFCO=types['OFCO'],
                archive_pins=PINS,eligible_nominal_scope=len({x['new'] for x in rev})>1 and bool(rev) and any(q['a']!=q['b'] for q in rev),
                eligible_exact_issue_time=False,learner_run=False)
if __name__=='__main__':print(json.dumps(build(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
