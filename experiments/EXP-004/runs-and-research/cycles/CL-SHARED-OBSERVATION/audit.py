"""Recompute from archived JSON, no broker or experiment imports."""
import hashlib
import json
from pathlib import Path
import sys

def audit(path):
    data = json.loads(Path(path).read_bytes())["diagnostic"]
    expected = {
        "full": ["version","menu","ok","already-issued","ok","already-issued","ok","version","ok","ok","total-cap"],
        "delta": ["interrupted","ok","ok","ok","ok","ok","ok"],
    }
    summary = {}
    for name,d in data.items():
        statements = []
        modes = [response["status"] for _,_,_,_,response in d["calls"]]
        if name == "contended":
            assert modes[0] == "ok" and sorted(modes[1:]) == ["epoch-cap"]*4+["ok"]*4
        else:
            assert modes == expected[name]
        one = {1: 0, 2: 0}
        breakdown = {}
        for epoch,kind,subject,interrupt,r in d["calls"]:
            if r["status"] != "ok":
                assert set(r) == {"status"}
                continue
            assert not interrupt
            if kind == "full":
                want = [[i,10*i+(1 if i<3 else 2 if epoch==2 and i<6 else 0)] for i in range(16)]
            elif kind == "delta":
                want = [{"parent":epoch-1,"epoch":epoch,"count":3}]
                want += [[i,10*i+epoch] for i in range(3*epoch-3,3*epoch)]
            else:
                i = int(subject)
                assert i in range(12)
                want = [{"key":i,"epoch":epoch,"signal":(i**2+epoch)%3}]
            assert r["records"] == want
            wire = json.dumps(want, sort_keys=True, separators=(",",":")).encode()
            statements.append([r["receipt"],epoch,kind,subject,len(want),len(wire),hashlib.sha256(wire).hexdigest()])
            one[epoch] += len(want)
            breakdown[kind] = breakdown.get(kind,0)+len(want)
        assert sorted(statements) == d["statement"]
        assert [r[0] for r in sorted(statements)] == list(range(1,len(statements)+1))
        assert max(one.values()) <= 20 and sum(one.values()) <= 35
        assert sorted(one.values()) == {"full":[17,18],"delta":[6,6],"contended":[0,20]}[name]
        summary[name] = {"accepted_records":breakdown,"by_epoch":one, "status_counts":{s:modes.count(s) for s in sorted(set(modes))}}
    return summary

if __name__ == "__main__":
    a,b = map(audit,sys.argv[1:])
    assert a==b
    print(json.dumps(a,indent=2))
