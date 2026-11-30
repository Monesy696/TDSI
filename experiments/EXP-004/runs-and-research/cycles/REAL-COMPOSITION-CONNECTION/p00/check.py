import csv,datetime as dt,hashlib,io,json,sqlite3,sys,zipfile
from collections import defaultdict
from itertools import product
from pathlib import Path
HASH='10b653ec53ade63049ec8606451edc4a864c2216a8e3f76fc5c59d907909faf2'
DAYS=['20261120','20261126','20261127','20261205','20261206']
LOWERS=(21600,43200,64800,84600,86400,88200)
A,X,B='place-alfcl','place-dwnxg','place-forhl'
DIRS=[(A,X,B,'Red','Orange'),(B,X,A,'Orange','Red')]
WEEK='monday tuesday wednesday thursday friday saturday sunday'.split()
def clock(s):
    h,m,v=map(int,s.split(':'))
    assert 0<=m<60 and 0<=v<60 and 0<=h<48
    return h*3600+m*60+v
def biz(s):return dt.datetime.strptime(s,'%Y%m%d').weekday()
def read(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
    with zipfile.ZipFile(path) as z:
        def rows(file):
            with z.open(file+'.txt') as f:
                yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
        meta=next(rows('feed_info'))
        assert meta['feed_start_date']<=min(DAYS)<=max(DAYS)<=meta['feed_end_date']
        stops={r['stop_id']:r for r in rows('stops')}
        assert all(s in stops for s in (A,X,B))
        parent={s:(r['parent_station'] or s) for s,r in stops.items() if (r['parent_station'] or s) in (A,X,B)}
        trips={r['trip_id']:(r['route_id'],r['service_id']) for r in rows('trips') if r['route_id'] in ('Red','Orange')}
        service={x[1] for x in trips.values()}
        cal={r['service_id']:(r['start_date'],r['end_date'],tuple(int(r[d]) for d in WEEK))
             for r in rows('calendar') if r['service_id'] in service}
        ex={}
        for r in rows('calendar_dates'):
            k=(r['service_id'],r['date'])
            if k[0] not in service or k[1] not in DAYS:continue
            assert k not in ex and r['exception_type'] in ('1','2')
            ex[k]=int(r['exception_type'])
        seen_set=set()
        ts=[]
        missing=0
        rows_all=0
        for r in rows('stop_times'):
            rows_all+=1
            st,t=r['stop_id'],r['trip_id']
            if st not in parent or t not in trips:continue
            order=int(r['stop_sequence']);key=(t,order)
            assert key not in seen_set
            seen_set.add(key)
            if not r['arrival_time'] or not r['departure_time']:
                missing+=1
                continue
            dep,arr=clock(r['departure_time']),clock(r['arrival_time'])
            assert arr<=dep
            ts.append((t,parent[st],order,dep,arr,int(r['pickup_type'] or 0),int(r['drop_off_type'] or 0)))
    return meta,trips,cal,ex,ts,rows_all,missing
def candidates(trips,ts):
    chain=defaultdict(list)
    for r in ts:chain[r[0]].append(r)
    legs=[]
    for t,rr in chain.items():
        route,svc=trips[t]
        for a,b in product(rr,repeat=2):
            if a[1]!=b[1] and a[2]<b[2] and a[5]==b[6]==0 and a[3]<=b[4]:
                legs.append((route,svc,t,a[1],b[1],a[3],b[4]))
    return legs
def active(s,d,cal,ex):
    if (s,d) in ex:return ex[s,d]==1
    return s in cal and cal[s][0]<=d<=cal[s][1] and bool(cal[s][2][biz(d)])
def best(py,cal,ex,day,delta,where,wrap):
    a,x,b,r,s=where
    lo=lambda t:t%86400 if wrap else t
    eligible1=[p for p in py if (p[0],p[3],p[4])==(r,a,x) and lo(p[5])>=delta and active(p[1],day,cal,ex)]
    eligible2=[q for q in py if (q[0],q[3],q[4])==(s,x,b) and active(q[1],day,cal,ex)]
    feasible=sorted((lo(q[6]),lo(p[5]),lo(p[6]),lo(q[5]),p[2],q[2]) for p,q in product(eligible1,eligible2)
          if lo(p[5])<=lo(p[6]) and lo(q[5])<=lo(q[6]) and lo(q[5])>=lo(p[6])+300)
    return [len(feasible), list(feasible[0][:4]) if feasible else None]
def sql_open(trips,cal,ex,ts):
    db=sqlite3.connect(':memory:')
    db.executescript('''
      CREATE TABLE trip(id text primary key, route text, svc text);
      CREATE TABLE cal(svc text primary key,start text,end text,mask text);
      CREATE TABLE ex(svc text,day text,val int,primary key(svc,day));
      CREATE TABLE point(id text,stop text,seq int,dep int,arr int,pick int,dropoff int);
      CREATE INDEX p ON point(id,seq);
    ''')
    db.executemany('INSERT INTO trip VALUES(?,?,?)',((i,*r) for i,r in trips.items()))
    db.executemany('INSERT INTO cal VALUES(?,?,?,?)',((i,a,b,''.join(map(str,m))) for i,(a,b,m) in cal.items()))
    db.executemany('INSERT INTO ex VALUES(?,?,?)',((s,d,v) for (s,d),v in ex.items()))
    db.executemany('INSERT INTO point VALUES(?,?,?,?,?,?,?)',ts)
    db.executescript('''
      CREATE TABLE leg AS SELECT t.route,t.svc,a.id,a.stop origin,b.stop dest,a.dep,b.arr
      FROM point a JOIN point b ON a.id=b.id JOIN trip t ON a.id=t.id
      WHERE a.seq < b.seq AND a.stop!=b.stop AND a.pick=0 AND b.dropoff=0 AND a.dep<=b.arr;
      CREATE INDEX sr ON leg(route,origin,dest,svc);
    ''')
    return db
def sql_best(db,d,t,where,cal_mode=True):
    a,x,b,r,s=where
    arg=dict(day=d,w=biz(d)+1,t=t,a=a,x=x,b=b,r=r,s=s,use_ex=int(cal_mode))
    q='''
    WITH active AS (
      SELECT DISTINCT j.svc FROM trip j LEFT JOIN cal c ON j.svc=c.svc
      LEFT JOIN ex e ON j.svc=e.svc AND e.day=:day AND :use_ex=1
      WHERE CASE WHEN e.val IS NOT NULL THEN e.val=1
          ELSE :day BETWEEN c.start AND c.end AND substr(c.mask,:w,1)='1' END
    )
    SELECT q.arr,p.dep,p.arr,q.dep,p.id,q.id FROM leg p JOIN leg q ON p.dest=q.origin
    WHERE p.route=:r AND q.route=:s AND p.origin=:a AND p.dest=:x AND q.dest=:b
      AND p.dep>=:t AND q.dep>=p.arr+300 AND p.svc IN active AND q.svc IN active
    ORDER BY 1,2,3,4,5,6
    '''
    got=db.execute(q,arg).fetchall()
    return [len(got),list(got[0][:4]) if got else None]
def run(path):
    meta,trips,cal,ex,ts,count,missing=read(path)
    legs=candidates(trips,ts)
    db=sql_open(trips,cal,ex,ts)
    assert len(legs)==db.execute('SELECT count(*) FROM leg').fetchone()[0]
    clock_examples=sum(max(r[3:5])>=86400 for r in ts)
    rows=[]
    for d,t,i in product(DAYS,LOWERS,range(2)):
        match=best(legs,cal,ex,d,t,DIRS[i],False)
        naive=best(legs,cal,{},d,t,DIRS[i],False)
        assert match==sql_best(db,d,t,DIRS[i])
        assert naive==sql_best(db,d,t,DIRS[i],False)
        rows.append([d,t,i,match,naive,best(legs,cal,ex,d,t,DIRS[i],True)])
    return dict(feed_sha256=HASH,feed_version=meta['feed_version'],feed_dates=[meta['feed_start_date'],meta['feed_end_date']],
        cells=rows,source_stop_time_rows=count,scoped_stop_time_rows=len(ts),
        red_orange_trips=len(trips),scoped_legs=len(legs),exclude_missing_times=missing,
        scoped_after_midnight_rows=clock_examples,scoped_exception_records=len(ex),sqlite=sqlite3.sqlite_version)
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,separators=(',',':')))
