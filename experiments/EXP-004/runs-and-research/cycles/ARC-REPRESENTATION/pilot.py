"""Only public ARC training tasks; actual paired learner and evaluator separation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types

HEAD="399030444e0ab0cc8b4e199870fb20b863846f34"
HERE=Path(__file__).resolve().parent
W00=HERE.parents[1]/"W00"/"gate"

def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def digest(x):
    return sha256(enc(x)).hexdigest()
def run(root):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==HEAD
    tree=root/"data"/"training"
    pool=sorted(tree.glob("*.json"),key=lambda p:digest(["ARC-TDSI-public-development-v1",p.stem]))
    assert len(pool)==400 and len(set(p.stem for p in pool))==400
    selected=pool[:48]
    sys.path.insert(0,str(W00))
    mod=types.ModuleType("arc_w00"); mod.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),mod.__file__,"exec"),mod.__dict__)
    record={}
    with tempfile.TemporaryDirectory(prefix="arc-pilot-") as tmp:
        mod.HERE=Path(tmp)
        shutil.copyfile(HERE/"direct.py",mod.HERE/"learner.py")
        for i,path in enumerate(selected):
            blob=path.read_bytes()
            task=json.loads(blob)
            public={"demos":task["train"],"inputs":[row["input"] for row in task["test"]]}
            out=[]
            def recv(msg):
                assert msg["op"]=="commit" and not out
                out.append(msg)
                return None
            mod.child(public,recv)
            report,=out
            pred=report["predictions"]
            # Test outputs go directly into comparison after learner exit.
            scored=[v["output"] for v in task["test"]]
            status="refused" if pred is None else "exact" if pred==scored else "wrong"
            record[path.stem]=dict(group="donor" if i<24 else "transfer-development",
                task_sha=sha256(blob).hexdigest(),visible_sha=digest(public),outcome=status,
                gold_sha=digest(scored),notes=report)
    res={group:Counter(r["outcome"] for r in record.values() if r["group"]==group)
         for group in ("donor","transfer-development")}
    return dict(corpus=HEAD,pool=len(pool),selected_count=len(selected),results=res,raw=record)
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
