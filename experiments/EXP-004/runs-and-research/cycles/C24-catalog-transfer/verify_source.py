"""Validate that the reduced contract masks agree with pinned upstream SQLite."""
from pathlib import Path
import sys,json,hashlib,base64,gzip,sqlite3
import oracle

f=Path(sys.argv[1]).resolve()
d=gzip.decompress(base64.b64decode((Path(__file__).parent/"data/music.json.gz.b64").read_bytes()))
q=sqlite3.connect(f.as_uri()+"?mode=ro&immutable=1",uri=True)
assert q.execute("PRAGMA quick_check").fetchall()==[("ok",)]
a=set(q.execute("SELECT DISTINCT Album.ArtistId,Track.GenreId FROM Album INNER JOIN Track ON Album.AlbumId=Track.AlbumId"))
p=set(q.execute("""SELECT PlaylistId,GenreId FROM (
    SELECT p.PlaylistId,t.GenreId,DENSE_RANK() OVER(PARTITION BY p.PlaylistId ORDER BY COUNT(*) DESC) rank
    FROM PlaylistTrack p INNER JOIN Track t ON p.TrackId=t.TrackId
    GROUP BY p.PlaylistId,t.GenreId
) WHERE rank=1"""))
reduced=oracle.oracle(json.loads(d))
assert reduced==dict(artist=a,playlist=p)
ha=hashlib.sha256(f.read_bytes()).hexdigest()
hb=hashlib.sha256(d).hexdigest()
assert ha=="7651ba378ac2fcd0dfc3c66fb101f7a7eed3ba39a612ec642b96e20702061f15"
assert hb=="3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187"
print(json.dumps(dict(integrity="ok",source_bytes=f.stat().st_size,source_sha=ha,
    reduced_bytes=len(d),reduced_sha=hb,sql_source_exact_counts={"artist":len(a),"playlist":len(p)},
    full_source_equals_projected_oracle=True,host_sqlite=sqlite3.sqlite_version),sort_keys=True,indent=2))
