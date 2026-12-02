"""Recompute candidate spaces, exact contracts, and layered costs from logs."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def seal(x):
    raw=json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def fit(examples):
    outcomes=[]
    for images in itertools.permutations((1,2,4)):
        for origin in range(8):
            rule=[origin^a^b^c for c in (0,images[2]) for b in (0,images[1]) for a in (0,images[0])]
            if all(rule[x]==y for x,y in examples):
                outcomes.append(rule)
    return outcomes


def analyse(primary,replay):
    assert primary["ipc"]==replay["ipc"] and primary["worlds"]==replay["worlds"]
    assert primary["ipc"]["processes"]==68
    stats={k:Counter() for k in ("dependency","sorted","periodic","disabled")}
    info={}
    for name,w in primary["worlds"].items():
        original={r["id"]:r for r in w["rows"]}
        assert list(original)==list(range(24))
        f=w["fit"]
        matching=fit(f["examples"])
        assert len(matching)==f["result"]["hypotheses"] and f["result"]["tested"]==48
        assert f["truth"] in matching
        cert=f["certificate"]
        if cert is None:
            assert len(matching)>1 and f["validated"]==0 and name=="ambiguous"
        else:
            assert matching==[f["truth"]] and f["validated"]==8
            assert cert["type"]==w["kind"] and cert["scope"]==w["scope"]
        for arm,r in w["arms"].items():
            if arm in ("dependency","sorted") and cert is not None:
                inspected=[i for i,a in original.items() if a["type"]==cert["type"] and a["source_version"]==2]
            elif arm=="periodic" and cert is not None:
                inspected=list(range(6))
            else:
                inspected=[]
            assert seal(r["initial"]["node"])==r["archive"]
            assert r["initial"]["node"]["rows"]==w["rows"]
            s=Counter()
            s["index_build_rows"]=r["initial"]["touched"]
            assert s["index_build_rows"]==(24 if arm in ("dependency","sorted") else 0)
            resumed=r["resumed"]
            s["archive_bytes"]=r["archive"]["size"]
            assert resumed["read_bytes"]==s["archive_bytes"]
            seen=resumed["inspected"]
            assert seen==[[i,original[i]["type"]==w["kind"],original[i]["source_version"]==2] for i in inspected]
            s["inspected"]=len(inspected)
            s["stale_rejected"]=sum(f and not v for _,f,v in seen)
            good=[original[i] for i,f,v in seen if f and v]
            assert resumed["node"]["active"]==good and resumed["node"]["certificate"]==cert
            if cert:
                assert not ({r["code"] for r in good}&{x for x,y in w["fit"]["examples"]})
            s["actual_recalls"]=len(good)
            good={a["id"]:a for a in good}
            for epoch,x in enumerate(r["terminals"]):
                assert [c[2] for c in x["calls"][:32]]==list(range(32))
                export=resumed["node"] if epoch else dict(scope=w["scope"],epoch=0,certificate=None,active=[])
                assert seal(export)==x["meta"]
                assert x["output"]["read_bytes"]==x["meta"]["size"]
                s["application_bytes"]+=x["meta"]["size"]
                answers=x["output"]["outputs"]
                assert len(answers)==x["output"]["calls"]==34 and answers[-2:]==["denied"]*2
                marks=["exact" if epoch and i in good else "refuse" for i in range(32)]
                for i,a in enumerate(answers[:-2]):
                    expected=[i,2,f["truth"][good[i]["code"]]] if epoch and i in good else None
                    assert a==expected
                    if i not in original:
                        assert a is None
                assert x["marks"]==marks+["denied"]*2
                for k,v in Counter(x["marks"]).items():
                    s[f"v{epoch}_{k}"]=v
            stats[arm].update(s)
            info.setdefault(name,{})[arm]=dict(s)
        assert [x["output"] for x in w["arms"]["dependency"]["terminals"]]==[x["output"] for x in w["arms"]["sorted"]["terminals"]]
        info[name]["hypotheses"]=len(matching)
    return dict(totals=stats,worlds=info,verified_replay=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(p)) for p in sys.argv[1:])),sort_keys=True,indent=2))
