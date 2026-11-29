from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

def audit(d):
    totals={}
    metrics=[]
    bits=(1,1,0,1,0,0,0)
    for world in d["worlds"]:
        cnt={}
        src=world["source"]
        value=src["r"]
        snap=src["capability"]
        source_class=src["class"]
        assert sorted(value)==list(range(7))
        assert len(source_class)==14
        lut=snap["table"]
        assert hashlib.sha256(json.dumps(snap,sort_keys=True,separators=(",",":")).encode()).hexdigest()==world["frozen_sha"]
        c=snap["source_map"]
        for i,j in enumerate(source_class):
            assert lut[c[i]]["marker"]==bits[j]
            nxt=src["row"]["public"]["graph"]["a"][i]
            ri=src["row"]["public"]["r"][i]
            assert lut[c[i]]["a"]==c[nxt]
            assert lut[c[i]]["r"]==c[ri]
        assert src["cost"]==sum(e["charged"] for e in src["events"])
        for row in world["rows"]:
            arm=row["mode"];kind=row["kind"];tr=row["row"]
            result=tr["result"]
            assert set(tr["public"])=={"mode","graph","probe_cap"}
            g=tr["public"]["graph"]
            truth=row["hidden_class"]
            q=[bits[value[(i+2)%7]] for i in range(7)]
            assert len(set(q))==2
            assert result["native"]==[k for j in g["a"] for k in [g["a"][j]]]
            for ex in tr["log"]:
                op=ex["request"]["op"]
                if op=="probe":
                    assert ex["reply"]=={"bit":bits[truth[ex["request"]["i"]]]}
                elif op=="submit":
                    assert ex["reply"] is None
                else:
                    assert op=="charge" and ex["reply"]=={"ok":True}
            actual=result["result"]
            status="refused" if actual is None else ("valid" if kind!="drift" and actual==[q[i] for i in truth] else "wrong")
            assert row["score"]=={"native":True,"status":status}
            cnt.setdefault(arm,Counter())[kind+"_"+status]+=1
            cnt[arm]["native_valid"]+=1
            cnt[arm]["marker_reads"]+=sum(e["request"]["op"]=="probe" for e in tr["log"])
        for arm,acct in world["accounts"].items():
            paid=0
            for rec in acct["ledger"]:
                paid+=rec["charged"]
                assert rec["after"]==paid
                assert rec["charged"]==rec["requested"] and rec["allowed"]
            assert paid==acct["total"]<=22000
            cnt[arm]["proxy"]+=paid
            totals.setdefault(arm,Counter()).update(cnt[arm])
        metrics.append({"seed":world["seed"],"metrics":cnt})
    return {"totals":totals,"worlds":metrics}

if __name__=="__main__":
    a,b=[json.loads(Path(x).read_text()) for x in sys.argv[1:]]
    a.pop("physical");b.pop("physical")
    assert a==b
    print(json.dumps(audit(a),sort_keys=True,indent=2))
