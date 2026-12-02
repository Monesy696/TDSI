"""Independent recomputation of costs, contracts, pairing, and information parity."""
import json
import sys
from collections import Counter
from statistics import mean
from pathlib import Path

NAMES=("cache","lease","periodic","value")

def audit(raw):
    assert len(raw["episodes"])==12
    by={}
    paired=[]
    for episode in raw["episodes"]:
        assert len(episode["world"])==18
        metrics={}
        for mode,r in episode["arms"].items():
            n=0
            ct=Counter()
            acts={}
            for line in r["log"]:
                m=line["msg"]
                if m["op"]=="open":
                    assert list(line["reply"])==["allowed","versions"]
                    assert line["reply"]["versions"]==episode["world"][m["t"]]["versions"]
                    for k in ("bad","x","visible"): assert k not in line["reply"]
                    c=0
                elif m["op"]=="probe":
                    assert line["reply"]=={"allowed":True,"bad":episode["world"][m["t"]]["visible"][m["i"]]}
                    c=2
                    ct["probe"]+=1
                else:
                    assert m["op"]=="act" and line["reply"]=={"allowed":True}
                    assert m["t"] not in acts
                    acts[m["t"]]=m["actions"]
                    v=m["met"]
                    c=sum(v.values())+v["evidence_writes"]+2*v["misses"]+v["invalidations"]+3+5*m["actions"].count("safe")
                    ct["fast"]+=m["actions"].count("fast")
                    ct["safe"]+=m["actions"].count("safe")
                n+=c
                assert line["charged"]==c and n==line["total"] and n<=1250
            assert n==r["spent"] and ct["probe"]==r["probes"]
            assert ct["fast"]+ct["safe"]==54
            assert len(r["score"])==54
            for j,row in enumerate(r["score"]):
                t,i=divmod(j,3)
                src=episode["world"][t]
                assert [t,i]==[row["t"],row["i"]]
                a=acts[t][i]
                assert a==row["route"]
                x=src["x"][i]
                expected=(3*x+6*i+5)%97
                offset=(3*(i+1) if a=="fast" and src["bad"][i] else 0)
                actual=(expected+offset)%97
                correct=actual==expected
                assert (expected,actual,correct)==(row["expected"],row["actual"],row["correct"])
                lt=(20,28,42)[i] if not correct else 0
                assert row["loss"]==lt
                ct["loss"]+=lt
                ct["wrong"]+=int(not correct)
            ct["work"]=n
            ct["total_objective"]=n+ct["loss"]
            ct["correct"]=54-ct["wrong"]
            metrics[mode]=ct
        assert metrics["lease"]==metrics["cache"]
        assert metrics["value"]["probe"]==metrics["periodic"]["probe"]==6
        d={k:metrics["value"][k]-metrics["periodic"][k] for k in ("correct","wrong","loss","work","total_objective")}
        paired.append({"seed":episode["seed"],"regime":episode["regime"],"difference":d})
        regime=by.setdefault(episode["regime"],{k:Counter() for k in NAMES})
        for k,v in regime.items():
            v.update(metrics[k])
    totals={k:sum((r[k] for r in by.values()),Counter()) for k in NAMES}
    return {"totals":totals,"by_regime":by,"paired":paired,
            "mean_paired_difference":{k:mean(d["difference"][k] for d in paired) for k in paired[0]["difference"]},
            "opportunities_per_arm":648}

if __name__=="__main__":
    r,s=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
    r.pop("physical");s.pop("physical")
    assert r==s
    print(json.dumps(audit(r),indent=2,sort_keys=True))
