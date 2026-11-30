# Independent set oracle; does not import the SQLite runner.
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sys


def sha(b):
    return hashlib.sha256(b).hexdigest()


def verify(path):
    root=Path(__file__).resolve().parent.parent
    source=gzip.decompress(base64.b64decode((root/"C24-catalog-transfer/data/music.json.gz.b64").read_bytes()))
    actual=json.loads(Path(path).read_text())
    assert actual["source"]==sha(source)
    keys=sorted(map(tuple,json.loads(source)["entry"]))
    results={}
    for name,count in (("sparse",4),("wide",2048)):
        results[name]={}
        for mode in ("snapshot","journal"):
            record=actual["data"][name][mode]
            active=set(keys)
            previous=sha(json.dumps([[*k,1] for k in keys],separators=(",",":")).encode())
            wire=0
            for epoch,r in enumerate(record["releases"],1):
                gone=keys[(epoch-1)*count:epoch*count]
                active.difference_update(gone)
                packet=r["packet"].encode()
                obj=json.loads(packet)
                assert obj["epoch"]==epoch and obj["parent"]==previous
                wire+=2*len(packet)
                previous=sha(packet)
                state=[[p,x,int((p,x) in active)] for p,x in keys]
                expected=sha(json.dumps(state,separators=(",",":")).encode())
                assert r["replica_state"]==[expected]*2
                if mode=="journal":
                    assert obj["count"]==count
                    assert obj["rows"]==[[i,*k,0] for i,k in enumerate(gone,1)]
                    assert r["negative"]==[["epoch","binding",0],["parent","binding",0],["omission","gap",0]]
                else:
                    assert obj["count"]==len(keys) and obj["rows"]==state
            assert len(record["releases"])==2
            assert wire==record["usage"]["wire"] and wire<=16*1024*1024
            assert record["ledger"][-1]["vm"]==record["usage"]["vm"]<=10_000_000
            for a,b in zip(record["ledger"],record["ledger"][1:]):
                assert all(b[k]>=a[k] for k in ("vm","wire","trace"))
            for k in ("vm","wire","trace"):
                assert record["ledger"][-1][k]==record["usage"][k]
            results[name][mode]=dict(**record["usage"],ledger=record["ledger"],
                                      exact_memberships=len(keys)*4,negative_rejections=6 if mode=="journal" else 0)
    return results


if __name__=="__main__":
    left,right=(verify(x) for x in sys.argv[1:])
    assert left==right, "logical replay mismatch"
    print(json.dumps(left,sort_keys=True,indent=2))
