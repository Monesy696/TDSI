"""Secondary fixed-evidence diagnostic; not another performance run."""
import json
from collections import Counter
from pathlib import Path
import sys

x=json.loads(Path(sys.argv[1]).read_text())
per={}
total=Counter()
for seed,w in x["worlds"].items():
    a=w["bits"]
    edges=a["edges"]
    closure={i:{i} for i in range(24)}
    for i in range(24):
        for u,v in edges:
            closure[u].add(v)
    for k in range(24):
        for u in range(24):
            if k in closure[u]:
                closure[u]|=closure[k]
    per[seed]={}
    for s in ("bits","removed"):
        for m in ("full","identity"):
            def ok(i,j):
                return j in closure[i] if m=="full" else i==j
            k=s+"+"+m
            n=sum(any(ok(x,b) and ok(c,y) for b,c in w[s]["paid"]) for x,y in a["targets"])
            per[seed][k]=n
            total[k]+=n
        check=s+("+"+("full" if s=="bits" else "identity"))
        assert per[seed][check]==w[s]["status"].count("valid")
print(json.dumps({"complete_construction_check":True,"total":total,"per":per},sort_keys=True,indent=2))
