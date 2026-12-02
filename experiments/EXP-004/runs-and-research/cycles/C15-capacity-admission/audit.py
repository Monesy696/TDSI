"""Independent recalc of cue tables, information bound, and executable output."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def enc(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def audit(a,b):
    assert all(a[k]==b[k] for k in ("worlds","ipc","adapter_examples"))
    assert a["ipc"]["processes"]==176 and a["adapter_examples"]==64
    summaries={}
    for mode in ("informative","uninformative"):
        trials=[w for w in a["worlds"].values() if w["regime"]==mode]
        assert len(trials)==8
        assert all(len(w["rows"])==2 and len(w["examples"])==4 for w in trials)
        conting=Counter((t["cue"],t["future"]) for t in trials)
        forecast=max(sum(conting[x,y] for x,y in zip("AB",mapping)) for mapping in itertools.product("AB",repeat=2))
        arms={m:Counter() for m in ["cue","ordinary","A","B","both"]}
        for t in trials:
            cert=t["certificate"]
            assert cert["type"]==t["future"] and cert["program"]==t["fit"]["fit"]
            assert t["fit"]["matching"]==1
            basis=[y^t["truth"][0] for y in (t["truth"][1],t["truth"][2],t["truth"][4])]
            assert sorted(basis)==[1,2,4]
            assert t["truth"]==[t["truth"][0]^u^v^w for w in (0,basis[2]) for v in (0,basis[1]) for u in (0,basis[0])]
            for arm,r in t["methods"].items():
                initial=r["admission"]["snapshot"]
                raw=enc(initial)
                assert hashlib.sha256(raw).hexdigest()==r["meta"]["sha"]
                assert len(raw)==r["meta"]["size"]==r["apply"]["read_bytes"]
                keep={rx["kind"]:rx for rx in initial["rows"]}
                assert len(keep)==(2 if arm=="both" else 1)
                if arm!="both":
                    assert len(raw)==t["cap"]
                    assert all(q["marker"].encode() not in raw for q in t["rows"] if q["kind"] not in keep)
                assert all(q in t["rows"] for q in keep.values())
                retained=keep.get(t["future"])
                expected=None if retained is None else [t["future"],retained["marker"],t["truth"][retained["code"]]]
                assert r["apply"]["outcomes"]==[expected,None,"denied"]
                verdict="exact" if expected is not None else "refuse"
                assert r["score"]==verdict
                counts=arms[arm]
                counts[verdict]+=1
                counts["mismatch_refused"]+=1
                counts["epoch_denied"]+=1
                counts["bytes_written"]+=len(raw)
                counts["bytes_read"]+=len(raw)
                counts["utility_evaluations"]+=r["admission"]["utility_evaluations"]
                counts["rows_retained"]+=len(keep)
        assert forecast==(6 if mode=="informative" else 4)
        assert [arms[m]["exact"] for m in ("cue","ordinary","A","B","both")]==[forecast,forecast,4,4,8]
        summaries[mode]=dict(contingency={x+y:conting[x,y] for x,y in itertools.product("AB",repeat=2)},
           cue_only_ceiling=forecast,methods=arms)
    return dict(regimes=summaries,ipc=a["ipc"],replay_logical_equal=True,confirmation=False)


if __name__=="__main__":
    print(json.dumps(audit(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
