import csv
import hashlib
import io
import json
import math
from pathlib import Path
import resource
import sys
import time
import zipfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "W00" / "gate"))
import run as iso
iso.HERE = here
colors = ("white", "red", "green", "blue")
expected = "584490fc05191c21debd75c70c94ee80358f66482694f98c21f405d695f1b3e9"


def score(y, p):
    e = [a-b for a, b in zip(y, p, strict=True)]
    return dict(mae=math.fsum(map(abs, e))/len(e),
                rmse=math.sqrt(math.fsum(x*x for x in e)/len(e)))


def load(z, c, i):
    name = f"lt_malus_v1/{c}_{i}.csv"
    with z.open(name) as f:
        rows = [(int(round(10*float(r["pol_1"]))), int(round(10*float(r["pol_2"]))),
                 float(r["vis_3"])) for r in csv.DictReader(io.TextIOWrapper(f))]
    assert len(rows) == 1000 and all(abs(a)<=900 and abs(b)<=900 and math.isfinite(y) for a,b,y in rows)
    return rows


def final(pair):
    a,b = pair
    return int(hashlib.sha256(f"c07-v1:{a}:{b}".encode()).hexdigest()[:8],16)%5 == 0


def selection(rows):
    values = {}
    for a,b,y in rows:
        if not final((a,b)):
            values.setdefault((a,b), y)
    chosen = []
    for i in range(8):
        p = min(values, key=lambda p: (abs(math.cos(math.radians((p[0]-p[1])/10))**2-i/7),p))
        chosen.append((*p,values.pop(p)))
    return len({(a,b) for a,b,_ in rows if not final((a,b))}), chosen


def main(path):
    start = time.monotonic()
    blob=path.read_bytes()
    assert hashlib.sha256(blob).hexdigest()==expected
    allout={}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        src=[load(z,c,i) for c in colors for i in (64,128)]
        for c in colors:
            rows=load(z,c,255)
            n, cal=selection(rows)
            targets=sorted(r for r in rows if final(r[:2]))
            assert not set(tuple(r[:2]) for r in cal) & set(tuple(r[:2]) for r in targets)
            outs=[]
            before=time.monotonic()
            iso.child({"source":src,"cal":cal,"predict":[r[:2] for r in targets]}, outs.append)
            assert len(outs)==1
            out=outs[0]
            assert set(out["models"])=={"learned","malus","pooled","free_phase","raw_periodic"}
            physical_s=time.monotonic()-before
            for m in out["models"].values():
                assert all(math.isfinite(v) for v in m["pred"])
                m["score"]=score([r[-1] for r in targets], m["pred"])
            allout[c]={"queries":cal,"n_unlabeled":n,"targets":targets,"fit":out,"child_wall_s":physical_s}
    macro={m:math.fsum(o["fit"]["models"][m]["score"]["mae"] for o in allout.values())/4
           for m in next(iter(allout.values()))["fit"]["models"]}
    s,children=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(json.dumps(dict(archive_sha256=expected, source_unique_labels_by_row=8000,
        source_rows_read_by_each_of_four_children=8000, target_new_labels_per_fit=8,
        total_unique_target_labels=32, final_rows=sum(len(a["targets"]) for a in allout.values()),
        conditions=allout, macro_mae=macro, physical=dict(wall_s=time.monotonic()-start,
        cpu_s=s.ru_utime+s.ru_stime+children.ru_utime+children.ru_stime,
        rss_kib=s.ru_maxrss, child_rss_kib=children.ru_maxrss)), allow_nan=False,sort_keys=True,separators=(",",":")))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
