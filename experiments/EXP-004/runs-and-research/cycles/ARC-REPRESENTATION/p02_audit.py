"""Independent random roster, answer and raw grouped comparison audit."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

def h(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def main(path,file):
    a=json.loads(Path(file).read_bytes())
    src={p.stem:p for p in (Path(path)/"data"/"training").glob("*.json")}
    prev=sorted(src,key=lambda p:h(["ARC-TDSI-public-development-v1",p]))[:48]
    ids=sorted(set(src)-set(prev),key=lambda p:h(["ARC-PALETTE-development-v1",p]))[:36]
    assert len(src)==400 and len(ids)==a["n"] and set(ids)==set(a["raw"]) and not (set(ids)&set(prev))
    scores={k:Counter() for k in a["summary"]}
    eligible={k:Counter() for k in a["summary"]}
    events=Counter()
    for k in ids:
        rec=a["raw"][k]
        file=src[k].read_bytes()
        t=json.loads(file)
        assert rec["file_sha"]==hashlib.sha256(file).hexdigest()
        assert rec["input_sha"]==h({"demos":t["train"],"inputs":[e["input"] for e in t["test"]]})
        gold=[e["output"] for e in t["test"]]
        assert rec["gold_sha"]==h(gold)
        for name,arm in rec["arms"].items():
            s=arm["submission"]
            y=s["prediction"]
            label="refused" if y is None else "exact" if y==gold else "wrong"
            assert label==arm["score"]
            if y is None:
                assert s["status"] in ("ambiguous","no-model")
            scores[name][label]+=1
            eligible[name][s["status"]]+=1
            events[name]+=s["work"].get("out_of_domain",0)
        left,right=map(lambda name:rec["arms"][name]["submission"],("relative","direct-csp"))
        assert (left["fits"],left["status"],left["prediction"])==(right["fits"],right["status"],right["prediction"])
    assert scores==a["summary"]
    print(json.dumps(dict(n=len(ids),scores=scores,status=eligible,out_of_domain=events),sort_keys=True,indent=2))

if __name__=="__main__":
    main(*sys.argv[1:])
