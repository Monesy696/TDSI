"""Read-only projection of pinned Chinook music relations; no purchase or person data."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

PROJECTION={
    "artist": "SELECT ArtistId FROM Artist ORDER BY 1",
    "album": "SELECT AlbumId,ArtistId FROM Album ORDER BY 1",
    "track": "SELECT TrackId,AlbumId,GenreId FROM Track ORDER BY 1",
    "genre": "SELECT GenreId FROM Genre ORDER BY 1",
    "playlist": "SELECT PlaylistId FROM Playlist ORDER BY 1",
    "entry": "SELECT PlaylistId,TrackId FROM PlaylistTrack ORDER BY 1,2",
}


def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def main():
    src=Path(sys.argv[1]).resolve()
    dq=sqlite3.connect(src.as_uri()+"?mode=ro&immutable=1",uri=True)
    projected={k:dq.execute(s).fetchall() for k,s in PROJECTION.items()}
    assert all(type(i) is int and i>0 for v in projected.values() for row in v for i in row)
    assert set(projected)==set(PROJECTION)
    raw=encode(projected)
    p=Path(sys.argv[2])
    p.write_bytes(base64.encodebytes(gzip.compress(raw,mtime=0)))
    print(json.dumps(dict(source_sha=hashlib.sha256(src.read_bytes()).hexdigest(),
                          projection_sha=hashlib.sha256(raw).hexdigest(),
                          raw_bytes=len(raw),row_counts={k:len(v) for k,v in projected.items()},
                          version=sqlite3.sqlite_version),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
