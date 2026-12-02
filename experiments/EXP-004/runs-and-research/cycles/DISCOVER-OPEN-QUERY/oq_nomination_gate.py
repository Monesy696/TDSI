"""Host runner for OQ1 nomination engineering; no terminal assessment."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import types

from oq_gate import opaque, SOURCE_HASH

HERE=Path(__file__).resolve().parent
W00=HERE.parents[1]/"W00"/"gate"
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
def main(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE_HASH
    data=json.loads(raw)
    view, partitions, ids=opaque(data)
    # Load the pinned existing launcher, changing only which child script it mounts.
    sys.path.insert(0,str(W00))
    code=compile((W00/"run.py").read_bytes(),str(W00/"run.py"),"exec")
    iso=types.ModuleType("isolated_w00")
    iso.__file__=str(W00/"run.py")
    exec(code,iso.__dict__)
    result={}
    with tempfile.TemporaryDirectory(prefix="oq1-learner-") as tmp:
        iso.HERE=Path(tmp)
        shutil.copyfile(HERE/"oq_nominate.py",iso.HERE/"learner.py")
        for p in ("residual","inclusion"):
            log=[]
            def capture(msg):
                assert msg["op"]=="submit" and not log
                log.append(msg)
                return None
            iso.child({**view,"policy":p}, capture)
            result[p],=log
    a,b=result["residual"],result["inclusion"]
    seq=lambda obj: [d["expr"] for d in obj["selected"]]
    assert all(len(set(tuple(tuple(x) for x in e) for e in seq(z)))==len(seq(z)) for z in (a,b))
    assert a["work"]==b["work"] and a["audit"]==b["audit"]
    print(json.dumps(dict(dev_sha=hashlib.sha256(canonical(view)).hexdigest(),
          input_rows=len(view["rows"]), potentials=len(a["audit"]),
          profiles_and_work_equal=True, selected_sets_differ=sorted(seq(a))!=sorted(seq(b)),
          bought_observations=0, terminals_run=0, established_capabilities=0,
          strategies=result),sort_keys=True,indent=2))
if __name__=="__main__":
    main(sys.argv[1])
