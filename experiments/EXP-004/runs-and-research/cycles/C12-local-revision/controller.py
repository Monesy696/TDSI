import hashlib
import itertools
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE = HERE
ARMS = ("support","local","full","refuse","stale")
WORLDS = (
    ("chain-x",6,[(0,1),(1,2),(3,4),(4,5),(0,2)],(1,2)),
    ("chain-y",6,[(0,1),(1,2),(3,4),(4,5),(3,5)],(1,2)),
    ("fork-x",9,[(0,1),(0,2),(1,3),(2,3),(3,4),(4,5),(6,7),(7,8),(3,5)],(4,5)),
    ("fork-y",9,[(0,1),(0,2),(1,3),(2,3),(3,4),(4,5),(6,7),(7,8),(6,8)],(4,5)),
)


def enc(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def truth(n,edges):
    t = [[i == j for j in range(n)] for i in range(n)]
    for i,j in edges:
        t[i][j] = True
    for k,i,j in itertools.product(range(n),repeat=3):
        t[i][j] |= t[i][k] and t[k][j]
    return t


def one(a, path=None):
    rows=[]
    iso.child(a, lambda row: rows.append(row), path)
    assert len(rows) == 1
    return rows[0]


def proc(worlds):
    records={}
    for name,n,edges,removed in worlds:
        post = [e for e in edges if e != removed]
        before, after = truth(n,edges), truth(n,post)
        calls = [[2,i,j] for i,j in itertools.product(range(n),repeat=2) if i != j]
        calls += [[1,*removed],[2,n,0]]
        expected = [after[i][j] for _,i,j in calls[:-2]] + ["denied","denied"]
        if name.endswith("y"):
            partner = records[name[:-1]+"x"]
            assert len(edges)==len(partner["edges"])
            assert before==truth(n,partner["edges"])
            assert removed==tuple(partner["event"]["remove"])
            assert expected!=partner["expected"]
        event=dict(remove=removed,from_version=1,to_version=2)
        arms={}
        for arm in ARMS:
            src=one(dict(phase="build",arm=arm,n=n,edges=edges))
            node = src["node"]
            assert node["version"] == 1 and node["n"] == n and node["arm"] == arm
            served = [[bool(row[j]) if arm=="support" else j in row for j in range(n)] for row in node["rows"]]
            assert served == before
            b1=enc(node)
            with tempfile.TemporaryDirectory(prefix="c12-") as d:
                p1,p2=Path(d)/"v1.json",Path(d)/"v2.json"
                p1.write_bytes(b1)
                new=one(dict(phase="revise",sha=sha(b1),event=event),p1)
                b2=enc(new["node"])
                p2.write_bytes(b2)
                got=one(dict(phase="apply",sha=sha(b2),calls=calls),p2)
                assert p1.read_bytes()==b1 and p2.read_bytes()==b2
            assert "adjacency" in node if arm in ("local","full") else "adjacency" not in node
            assert new["node"]["version"] == 2 and len(got["answers"])==len(calls)
            assert new["read_bytes"]==len(b1) and got["read_bytes"]==len(b2)
            arms[arm]=dict(build=src,revision=new,terminal=got,bytes_written=[len(b1),len(b2)],
                           sha=[sha(b1),sha(b2)])
        records[name]=dict(n=n,edges=edges,event=event,calls=calls,expected=expected,arms=arms)
    return records


def main():
    t=time.monotonic()
    rec=proc(WORLDS)
    r,c = resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=rec, physical=dict(wall_s=time.monotonic()-t,
                    cpu_s=r.ru_utime+r.ru_stime+c.ru_utime+c.ru_stime,
                    rss_kib=r.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__ == "__main__":
    main()
