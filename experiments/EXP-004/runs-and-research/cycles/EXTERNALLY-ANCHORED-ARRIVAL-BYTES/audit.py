"""No imports from source gate: reconstruct the selected archive slice by SQLite."""
import collections, gzip, hashlib, json, pathlib, sqlite3, sys
raw=pathlib.Path(sys.argv[1]).read_bytes(); s=json.loads(raw);src=pathlib.Path(sys.argv[2])
db=sqlite3.connect(':memory:')
db.executescript('''
CREATE TABLE a (dtg text,tau integer,lat integer,lon integer,wind integer,bytes integer);
CREATE TABLE b (dtg text,lat integer,lon integer,wind integer);
CREATE TABLE cycles(i integer,clock text primary key);
''')
stamp=lambda x:f'{x[:4]}-{x[4:6]}-{x[6:8]} {x[8:10]}:00:00'
signed=lambda x:int(x[:-1])*('NE'.find(x[-1])>=0 or -1)
def source(name):
    p=(src/name).read_bytes(); assert hashlib.sha256(p).hexdigest()==s['archive_pins'][name]
    for q in gzip.decompress(p).splitlines(keepends=True):
        yield len(q),[x.strip() for x in q.decode('ascii').split(',')]
C=[]
for i in range(11):
    t=db.execute("select datetime('2023-08-27 00:00', ?)",(f'+{i*12} hours',)).fetchone()[0]
    C.append(t);db.execute('insert into cycles values (?,?)',(i,t))
ofco=0
for sz,r in source('aal082023.dat.gz'):
    ofco+=r[4]=='OFCO'
    if r[4]=='OFCL' and stamp(r[2]) in C and int(r[5]) in [12,24,36,48,60,72,96,120]:
        db.execute('insert into a values (?,?,?,?,?,?)',(stamp(r[2]),int(r[5]),signed(r[6]),signed(r[7]),int(r[8]),sz))
for _,r in source('bal082023.dat.gz'):
    if r[:2]==['AL','08'] and r[4]=='BEST' and r[3] in ('','0','00') and r[5]=='0':
        db.execute('insert into b values (?,?,?,?)',(stamp(r[2]),signed(r[6]),signed(r[7]),int(r[8])))
db.executescript('''
create view sa as select distinct a.dtg,datetime(a.dtg,printf('+%d hours',a.tau)) t,a.tau,a.lat,a.lon,a.wind from a;
create view sb as select distinct * from b;
''')
def iso(t):return t[:16].replace(' ','T')+'Z'
cycle=[]; rev=[]
for t in C:
    count,nums=db.execute('select count(*),coalesce(sum(bytes),0) from a where dtg=?',(t,)).fetchone()
    targets=[]
    st='select sa.t,tau,sa.lat,sa.lon,sa.wind,sb.lat,sb.lon,sb.wind from sa left join sb on sa.t=sb.dtg where sa.dtg=? order by sa.t'
    for m,tau,l,o,v,l1,o1,v1 in db.execute(st,(t,)):
        targets.append(dict(valid=iso(m),tau=tau,forecast=[l,o,v],final=None if v1 is None else [l1,o1,v1]))
    cycle.append(dict(cycle=iso(t),raw_bytes=nums,raw_records=count,targets=targets))
for a,b,v,lat1,lon1,w1,lat2,lon2,w2,g1,g2,gw in db.execute('''
  select c.clock,n.clock,a.t,a.lat,a.lon,a.wind,nw.lat,nw.lon,nw.wind,sb.lat,sb.lon,sb.wind
  from cycles c join cycles n on c.i+1=n.i join sa a on a.dtg=c.clock
  join sa nw on nw.dtg=n.clock and a.t=nw.t join sb on sb.dtg=a.t order by c.i,a.t
  '''):
    rev.append(dict(old=iso(a),new=iso(b),valid=iso(v),a=[lat1,lon1,w1],b=[lat2,lon2,w2],truth=[g1,g2,gw],
               wind_error_before=abs(w1-gw),wind_error_after=abs(w2-gw)))
cnt=collections.Counter('improved' if v['wind_error_after']<v['wind_error_before'] else 'worse' if v['wind_error_after']>v['wind_error_before'] else 'equal' for v in rev)
assert cycle==s['cycles'] and rev==s['revisions'] and cnt==s['counts']
assert ofco==s['tech_OFCO'] and db.execute('select count(*) from sb').fetchone()[0]==s['best_points']
assert s['eligible_nominal_scope']==(len({x['new'] for x in rev})>1 and bool(rev) and any(q['a']!=q['b'] for q in rev))
assert not s['eligible_exact_issue_time'] and not s['learner_run']
print(json.dumps(dict(status='PASS',sha256=hashlib.sha256(raw).hexdigest(),packets=len(cycle),bytes=sum(x['raw_bytes'] for x in cycle),
    candidate_valid_targets=sum(len(x['targets']) for x in cycle),final_targets=sum(v['final'] is not None for x in cycle for v in x['targets']),
    matched_revisions=len(rev),wind_error=cnt),sort_keys=True,indent=2))
