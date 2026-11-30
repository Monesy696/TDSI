import hashlib
import json
import sqlite3
import sys

NAMES=["present","two-tracks","two-albums","mono","dominant","absent"]


def summary(a,d):
    roles=a["role"]
    arm=a["arm"]
    if arm=="denied":
        return {},0,{ "row_loops":0,"vm_ticks_100":0}
    ret={}
    if arm=="sql":
        con=sqlite3.connect(":memory:")
        con.executescript("CREATE TABLE albums(id INTEGER PRIMARY KEY, artist INTEGER);"
                          "CREATE TABLE tracks(id INTEGER PRIMARY KEY, album INTEGER, genre INTEGER);"
                          "CREATE TABLE entries(p INTEGER,t INTEGER);")
        ticks=0
        def tick():
            nonlocal ticks
            ticks+=1
        con.set_progress_handler(tick,100)
        con.executemany("INSERT INTO albums VALUES (?,?)",d["album"])
        con.executemany("INSERT INTO tracks VALUES (?,?,?)",d["track"])
        con.executemany("INSERT INTO entries VALUES (?,?)",d["entry"])
        sql= ("SELECT a.artist,t.genre,count(*),count(DISTINCT t.album) FROM tracks t"
              " JOIN albums a ON a.id=t.album GROUP BY 1,2" if roles=="artist" else
              "SELECT e.p,t.genre,count(*),count(DISTINCT t.album) FROM entries e"
              " JOIN tracks t ON t.id=e.t GROUP BY 1,2")
        for entity,g,n,k in con.execute(sql):
            ret.setdefault(str(entity),{})[str(g)]=[n,k]
        return ret,sum(len(r) for r in d.values()),dict(row_loops=0,vm_ticks_100=ticks)
    if roles=="artist":
        parent=dict(d["album"])
        pairs=((parent[alb],alb,g) for _,alb,g in d["track"])
        loops=len(d["album"])+len(d["track"])
    else:
        track={t:(alb,g) for t,alb,g in d["track"]}
        pairs=((p,*track[t]) for p,t in d["entry"])
        loops=len(d["track"])+len(d["entry"])
    for e,alb,g in pairs:
        x=ret.setdefault(str(e),{}).setdefault(str(g),[0,set()])
        x[0]+=1
        x[1].add(alb)
    return {e:{g:[n,len(s)] for g,(n,s) in x.items()} for e,x in ret.items()},sum(len(r) for r in d.values()),dict(row_loops=loops,vm_ticks_100=0)


def call(stats,r,p):
    e,g=p
    bucket=stats.get(str(e),{})
    n,k=bucket.get(str(g),(0,0))
    if r=="present": return n>0
    if r=="two-tracks": return n>=2
    if r=="two-albums": return k>=2
    if r=="mono": return n>0 and len(bucket)==1
    if r=="dominant": return n>0 and n==max(v[0] for v in bucket.values())
    if r=="absent": return n==0
    raise ValueError(r)


def main():
    a=json.loads(sys.stdin.readline())
    b=open("/snapshot.json","rb").read()
    assert hashlib.sha256(b).hexdigest()==a["sha"]
    phase=a["phase"]; d=json.loads(b)
    n=0
    if phase=="build":
        stats,charged,t=summary(a,d)
        res=dict(stats=stats,charged=charged,build=t)
    else:
        def test(rule,p):
            nonlocal n
            n+=1
            return call(d["stats"],rule,p)
        if phase=="learn":
            obs=d["obs"]+a["labels"]
            pool=[]
            for f in NAMES if d["arm"]!="denied" else []:
                if all(test(f,[e,g])==v for e,g,v in obs):
                    pool.append(f)
            res=dict(pool=pool,winner=pool[0] if len(pool)==1 else None)
        else:
            assert phase=="apply"
            rule=d["winner"]
            res=dict(output=[None if rule is None else test(rule,p) for p in a["goals"]])
    res.update(read_bytes=len(b),tests=n)
    print(json.dumps(res,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
