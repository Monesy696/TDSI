"""Independent SQL membership truth; tasks are not exposed to the learner."""
import sqlite3


def oracle(d):
    c=sqlite3.connect(":memory:")
    c.executescript("""
    CREATE TABLE x(AlbumId INTEGER PRIMARY KEY,ArtistId INT);
    CREATE TABLE y(TrackId INTEGER PRIMARY KEY,AlbumId INT,GenreId INT);
    CREATE TABLE z(PlaylistId INT,TrackId INT,PRIMARY KEY(PlaylistId,TrackId)) WITHOUT ROWID;
    """)
    for table,name,args in (("x","album","?,?"),("y","track","?,?,?"),("z","entry","?,?")):
        c.executemany("INSERT INTO "+table+" VALUES ("+args+")",d[name])
    assert c.execute("SELECT COUNT(*) FROM y WHERE AlbumId NOT IN(SELECT AlbumId FROM x)").fetchone()==(0,)
    assert c.execute("SELECT COUNT(*) FROM z WHERE TrackId NOT IN(SELECT TrackId FROM y)").fetchone()==(0,)
    artist=c.execute("SELECT DISTINCT x.ArtistId,y.GenreId FROM x,y WHERE x.AlbumId=y.AlbumId").fetchall()
    playlist=c.execute("""
      WITH tally AS (SELECT z.PlaylistId,y.GenreId,COUNT(*) AS n FROM z,y
                     WHERE z.TrackId=y.TrackId GROUP BY z.PlaylistId,y.GenreId)
      SELECT q.PlaylistId,q.GenreId FROM tally q
      WHERE NOT EXISTS (SELECT 1 FROM tally other
                        WHERE other.PlaylistId=q.PlaylistId AND other.n>q.n)
    """).fetchall()
    return {"artist":set(artist),"playlist":set(playlist)}
