"""Post-hoc version-space geometry, based only on already observed training receipts."""
import json,sys
from pathlib import Path
from learner import at,compile_library
r=json.loads(Path(sys.argv[1]).read_bytes())
lib=compile_library({k:v["representation"] for k,v in r["donors"].items()},True)
o={}
for lang,w in r["worlds"].items():
 pay=w["recombine-active"]["calls"]
 models=[i for i in lib if all(at(i,q["n"])==q["v"] for q in pay)]
 distinct=[n for n in range(10000) if len({at(m,n) for m in models})>1]
 o[lang]=dict(routes=[lib[m] for m in models],disagreement=distinct,legal=sorted(set(distinct)&set(r["menu"])))
print(json.dumps(o,sort_keys=True,indent=2))
