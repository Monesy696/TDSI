import csv,hashlib,io,zipfile
from collections import defaultdict
DAYS=[f'2026-12-{d:02}' for d in range(7,11)]
CUTS=[26580,47460,81660,86820]
DIR=(('Blue','place-wondl','place-state'),('Orange','place-state','place-forhl'),
     ('Orange','place-forhl','place-state'),('Blue','place-state','place-wondl'))
def records(src,p0,tag):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==p0.HASH
    with zipfile.ZipFile(src) as z:
        def rows(n):
            with z.open(n+'.txt') as f:
                yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
        stops={}
        for r in rows('stops'):
            pl=r['parent_station'] or r['stop_id']
            if pl in {x for _,a,b in DIR for x in (a,b)}:
                stops[r['stop_id']]=pl
        trips={r['trip_id']:(r['route_id'],r['service_id']) for r in rows('trips') if r['route_id'] in ('Blue','Orange')}
        wanted={s for _,s in trips.values()}
        cal={r['service_id']:(r['start_date'],r['end_date'],tuple(int(r[d]) for d in p0.WEEK))
            for r in rows('calendar') if r['service_id'] in wanted}
        ex={(r['service_id'],r['date']):int(r['exception_type']) for r in rows('calendar_dates')
            if r['service_id'] in wanted and r['date'] in p0.DAYS}
        points=[]
        for r in rows('stop_times'):
            t,s=r['trip_id'],r['stop_id']
            if t not in trips or s not in stops:continue
            assert r['departure_time'] and r['arrival_time']
            points.append((t,stops[s],int(r['stop_sequence']),p0.clock(r['departure_time']),p0.clock(r['arrival_time']),
                           int(r['pickup_type'] or 0),int(r['drop_off_type'] or 0)))
    data={str(i):[] for i in range(4)}
    keys={x:str(i) for i,x in enumerate(DIR)}
    # Trip IDs stay raw in memory to preserve the total tie order; archived traces hash topology.
    for r,s,t,a,b,d,e in p0.candidates(trips,points):
        k=keys.get((r,a,b))
        if k is not None:data[k].append([t,tag(s),d,e])
    assert all(data.values())
    return trips,cal,ex,points,{k:sorted(v) for k,v in data.items()}
