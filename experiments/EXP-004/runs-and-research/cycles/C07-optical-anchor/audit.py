"""Independent outcome and split accounting from archived raw predictions."""
import csv
import hashlib
import io
import json
import math
import statistics
import sys
import zipfile

p,r=[json.load(open(a)) for a in sys.argv[1:3]]
for x in (p,r):
    del x["physical"]
    for d in x["conditions"].values():
        del d["child_wall_s"]
assert p==r
assert p["total_unique_target_labels"]==len(p["conditions"])*8
per={}
with zipfile.ZipFile(sys.argv[3]) as z:
    for c,d in p["conditions"].items():
        f=io.TextIOWrapper(z.open(f"lt_malus_v1/{c}_255.csv"))
        rows=[(round(float(row["pol_1"])*10),round(float(row["pol_2"])*10),float(row["vis_3"]))
              for row in csv.DictReader(f)]
        test=[]; pool={}
        for a,b,y in rows:
            h=hashlib.sha256(b"c07-v1:%d:%d"%(a,b)).digest()
            if int.from_bytes(h[:4],"big")%5:
                pool.setdefault((a,b),y)
            else:
                test.append((a,b,y))
        assert [tuple(q) for q in d["targets"]]==sorted(test)
        assert len(pool)==d["n_unlabeled"]
        assert len({tuple(q[:2]) for q in d["queries"]})==len(d["queries"])==8
        for i,(a,b,y) in enumerate(d["queries"]):
            assert pool[(a,b)]==y
            distance=lambda p: (abs(math.cos((p[0]-p[1])*math.pi/1800)**2-i/7),p)
            best=min(pool,key=distance)
            assert distance((a,b))[0] <= distance(best)[0]+1e-12
            del pool[(a,b)]
        per[c]={}
        for m,fit in d["fit"]["models"].items():
            err=[t[2]-y for t,y in zip(d["targets"],fit["pred"],strict=True)]
            mae=statistics.mean(map(abs,err))
            rmse=math.sqrt(statistics.mean([x*x for x in err]))
            assert math.isclose(mae,fit["score"]["mae"],rel_tol=1e-12)
            assert math.isclose(rmse,fit["score"]["rmse"],rel_tol=1e-12)
            per[c][m]=mae
macro={m:statistics.mean(x[m] for x in per.values()) for m in p["macro_mae"]}
assert all(math.isclose(v,p["macro_mae"][m],rel_tol=1e-12) for m,v in macro.items())
print(json.dumps({"status":"pass","exact_logical_replay":True,"per_mae":per,"macro_mae":macro,
                  "final_rows":p["final_rows"],"fixed_label_matches":True},sort_keys=True,indent=2))
