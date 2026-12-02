"""Independent verification of all real roster items and score categories."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def main(path,raw):
    x=json.loads(Path(raw).read_bytes())
    source=Path(path)/"corpus"
    counts={k:Counter() for k in ("learned","direct","local")}
    reasons={k:Counter() for k in counts}
    ambiguous=[]
    roster=set()
    for group in ("InsideOutside","FilledNotFilled","HorizontalVertical"):
        for p in (source/group).glob("*.json"):
            k=group+"/"+p.stem; roster.add(k)
            rec=x["raw"][k]
            content=p.read_bytes(); t=json.loads(content)
            assert sha256(content).hexdigest()==rec["source_sha"]
            assert digest(dict(demos=t["train"],inputs=[z["input"] for z in t["test"]]))==rec["visible_sha"]
            gold=[z["output"] for z in t["test"]]
            assert digest(gold)==rec["gold_sha"]
            for arm, r in rec["arms"].items():
                sub=r["submission"]
                state="refused" if sub["prediction"] is None else "exact" if sub["prediction"]==gold else "wrong"
                assert state==r["score"]
                counts[arm][state]+=1
                reasons[arm][sub["reason"]]+=1
                if arm=="learned" and sub["reason"]=="ambiguity":
                    ambiguous.append([k,len(sub["fits"])])
    assert len(roster)==30 and set(x["raw"])-roster=={"fixture-positive","fixture-ambiguous"}
    assert x["raw"]["fixture-positive"]["arms"]["learned"]["score"]=="exact"
    assert x["raw"]["fixture-ambiguous"]["arms"]["learned"]["submission"]["reason"]=="ambiguity"
    print(json.dumps(dict(roster=len(roster),counts=counts,reasons=reasons,ambiguous=sorted(ambiguous)),
          sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
