import hashlib,json,sqlite3,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes());p=Path(sys.argv[2]).resolve()
assert hashlib.sha256(p.read_bytes()).hexdigest()==x['source']
db=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
truth={}
ids=[a for a, in db.execute('SELECT PlaylistId FROM Playlist ORDER BY 1')]
for k,q in {
 'genre':'SELECT DISTINCT t.GenreId FROM Track t WHERE EXISTS (SELECT 1 FROM PlaylistTrack rel WHERE rel.PlaylistId=? AND rel.TrackId=t.TrackId) ORDER BY 1',
 'artist':'SELECT DISTINCT a.ArtistId FROM Album a WHERE EXISTS (SELECT 1 FROM Track t JOIN PlaylistTrack rel ON rel.TrackId=t.TrackId WHERE rel.PlaylistId=? AND t.AlbumId=a.AlbumId) ORDER BY 1'}.items():
 truth[k]=[[j for j, in db.execute(q,(i,))] for i in ids]
assert x['projection_bytes']==124783
a={}
for name,r in x['result'].items():
    assert r['old']['genre']==truth['genre']==r['final']['genre'] and r['qualified_before_extension']
    assert r['final']['unsupported'] is None
    v=r['final']['artist']; good=name in ('typed','ordinary')
    assert v==truth['artist'] if good else v is None
    n=len(truth['artist']); total=0
    for m in r['ledger']:
        c=sum(len(json.dumps(m[k],sort_keys=True,separators=(',',':')).encode())+1 for k in ('request','reply'))
        assert c==m['bytes'];total+=c
    a[name]=dict(old=len(ids),exact=n if good else 0,refused=0 if good else n,wrong=0,bytes=total,
                 new_path=r['latter']['routes']['artist'],old_path=r['first']['routes']['genre'],state_bytes=r['state_bytes'])
assert a['typed']==a['ordinary']
print(json.dumps(dict(arms=a,playlists=len(ids),nonempty_new=sum(bool(z) for z in truth['artist']),artist_ids=sum(map(len,truth['artist']))),indent=2,sort_keys=True))
