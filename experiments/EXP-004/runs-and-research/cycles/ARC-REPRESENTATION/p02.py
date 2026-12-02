"""Fixed cohorts, three same-data arms, exact output only after children exit."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys,tempfile,types
from pilot import HEAD,W00,HERE,digest

def run(source):
    assert subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==HEAD
    pool=list((source/"data"/"training").glob("*.json"))
    assert len(pool)==400
    seen={p.stem for p in sorted(pool,key=lambda p:digest(["ARC-TDSI-public-development-v1",p.stem]))[:48]}
    tasks=sorted((p for p in pool if p.stem not in seen),key=lambda p:digest(["ARC-PALETTE-development-v1",p.stem]))[:36]
    sys.path.insert(0,str(W00))
    iso=types.ModuleType("role")
    iso.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),iso.__file__,"exec"),iso.__dict__)
    raw={}
    with tempfile.TemporaryDirectory(prefix="arc-p02-") as d:
        iso.HERE=Path(d)
        primitive=(HERE/"direct.py").read_text().split('if __name__=="__main__":')[0]
        (iso.HERE/"learner.py").write_text(primitive+"\n"+(HERE/"palette.py").read_text())
        for path in tasks:
            code=path.read_bytes()
            t=json.loads(code)
            common={"demos":t["train"],"inputs":[r["input"] for r in t["test"]]}
            preds={}
            for arm in ("relative","direct-csp","absolute"):
                log=[]
                def submit(x):
                    assert not log and x["op"]=="commit"
                    log.append(x)
                    return None
                iso.child({**common,"arm":arm},submit)
                preds[arm],=log
            a,b=preds["relative"],preds["direct-csp"]
            assert all(a[k]==b[k] for k in ("fits","status","prediction"))
            gold=[r["output"] for r in t["test"]]
            out={arm:dict(submission=p,score=("refused" if p["prediction"] is None else "exact" if p["prediction"]==gold else "wrong"))
                 for arm,p in preds.items()}
            raw[path.stem]=dict(input_sha=digest(common),file_sha=sha256(code).hexdigest(),gold_sha=digest(gold),arms=out)
    summary={arm:dict(Counter(r["arms"][arm]["score"] for r in raw.values())) for arm in ("relative","direct-csp","absolute")}
    return dict(corpus=HEAD,n=len(raw),summary=summary,raw=raw)
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
