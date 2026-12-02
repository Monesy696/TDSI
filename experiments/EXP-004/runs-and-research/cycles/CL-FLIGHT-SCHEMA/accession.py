"""Prepare a small, hash-pinned relational projection; does not fit any learner."""
import collections
import csv
import datetime
import hashlib
import json
from pathlib import Path
import sys
import warnings

import pandas
import rdata

PIN="df98ef215aa8216fe0838a0b8ac5bada646d814c"
FILES={
 "flights":"30252b3d787e832c1f7c9cb5adf270ea595f54e5dcb1d96778463a58ff79e714",
 "planes":"64851bb6f3b84d104841687ba55b0da3d4aa446d8839fd35584f8521b2001966",
 "weather":"898f2fe9d78cf22dfb16e8275d5fdb59468a4a5b5ec3917fc47e52054c29397b"}
MONTHS=(1,7,11)
BUDGET=192

def sha(x): return hashlib.sha256(x).hexdigest()
def rank(i): return sha(f"nyc2013:sample1:{i}".encode())
def encode(o): return (json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def integer(x):
    if pandas.isna(x): return None
    assert isinstance(x, (int, float)) or type(x).__module__=="numpy"
    y=int(x)
    assert x==y
    return y
def text(x): return None if pandas.isna(x) else str(x)
def local_time(y,m,d,h): return integer(y)*1000000+integer(m)*10000+integer(d)*100+integer(h)

def main():
    root=Path(sys.argv[1])
    dest=Path(sys.argv[2])
    data={}
    for k,h in FILES.items():
        fn=root/"data"/(k+".rda")
        assert sha(fn.read_bytes())==h
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="Missing constructor for R class")
            data[k]=rdata.read_rda(fn)[k]
    fs=data["flights"]; wt=data["weather"]; pt=data["planes"]
    w=[]; o={}
    for i,r in enumerate(wt[["origin","time_hour","year","month","day","hour","wind_dir","visib"]].itertuples(index=False,name=None)):
        a,utc,y,m,d,h,wind,vis=r
        k=(text(a),integer(utc))
        assert k not in o
        o[k]=i
        w.append([i,*k,local_time(y,m,d,h),integer(wind),None if pandas.isna(vis) else float(vis)])
    native_csv=set()
    with (root/"data-raw/weather.csv").open() as fp:
        for z in csv.DictReader(fp):
            native_csv.add((z["origin"],int(datetime.datetime.fromisoformat(z["time_hour"].replace("Z","+00:00")).timestamp())))
    assert native_csv==set(o), "different native CSV and RData UTC key sets"
    collisions={k:v for k,v in collections.Counter((a,l) for _,a,_,l,_,_ in w).items() if v>1}
    p=[]
    for i,r in enumerate(pt[["tailnum","year","manufacturer","engines","seats"]].itertuples(index=False,name=None)):
        t,y,m,e,s=r
        p.append([i,text(t),integer(y),text(m),integer(e),integer(s)])
    f={}
    for m in MONTHS:
        # Dataframe retains original row order from the upstream RData object.
        idx=sorted((i for i,x in enumerate(fs.month) if x==m),key=rank)[:BUDGET]
        f[m]=[]
        for i,r in zip(sorted(idx),fs.iloc[sorted(idx)][["origin","dest","tailnum","carrier","time_hour","year","month","day","hour"]].itertuples(index=False,name=None)):
            a,b,t,c,u,y,mo,d,h=r
            f[m].append([i,text(a),text(b),text(t),text(c),integer(u),local_time(y,mo,d,h)])
    wm={m:[r for r in w if (r[3]//10000)%100==m] for m in MONTHS}
    ppids={r[3] for v in f.values() for r in v if r[3] is not None}
    ps=[r for r in p if r[1] in ppids]
    # Include the whole target aircraft table so held-out identifiers are not
    # inferred from which target rows happened to be sampled.
    body=dict(source=PIN, tables=dict(weather=wm,flights=f,planes=p))
    raw=encode(body)
    dest.write_bytes(raw)
    print(json.dumps(dict(source=PIN,source_sha=FILES,projection_sha=sha(raw),projection_bytes=len(raw),
          source_size={k:len(v) for k,v in data.items()},raw_weather_key_match=len(native_csv),
          duplicate_local=[dict(station=a,local=l,count=x) for (a,l),x in sorted(collisions.items())],
          counts=dict(flights={m:len(v) for m,v in f.items()},weather={m:len(v) for m,v in wm.items()},
                      planes=len(p),matched_aircraft_training_or_holdout_rows=len(ps)),
          projection_weather_join_match={m:sum((r[1],r[5]) in o for r in v) for m,v in f.items()}),
          indent=2,sort_keys=True))

if __name__=="__main__": main()
