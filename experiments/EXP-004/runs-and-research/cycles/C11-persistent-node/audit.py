"""Independent explicit path expansion, witness checks and resource totals."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

a,b=[json.loads(Path(x).read_text()) for x in sys.argv[1:]]
for o in (a,b): del o["physical"]
assert a==b
total={}
per={}
for seed,arms in a["worlds"].items():
    per[seed]={}
    z=arms["bits"]
    for other in ("list","rebuild"):
        assert all(z[k]==arms[other][k] for k in ("paid","targets","terminal","status"))
    for arm,o in arms.items():
        edges={tuple(x) for x in o["edges"]}
        reachable={(x,x) for x in range(24)}|edges
        while True:
            r=reachable|{(a,d) for a,b in reachable for c,d in edges if b==c}
            if r==reachable: break
            reachable=r
        assert all((y,x) not in r for x,y in edges)
        lower=o["lower"]["node"]
        for i,q in enumerate(lower["rows"]):
            seen={j for j in range(24) if (i,j) in r}
            assert (set(q) if isinstance(q,list) else {j for j in range(24) if q & 2**j})==seen
        evidence=dict(o["paid"])
        assert len(evidence)==5
        wire=o["acquired"]["upper"]["table"]
        assert o["terminal"]["selected"]==[wire[x].get(str(y)) for x,y in o["targets"]]
        marks=[]
        for (x,y),p in zip(o["targets"],o["terminal"]["selected"],strict=True):
            if p is None:
                marks.append("refused")
            else:
                u,v=p
                assert (x,u) in r and (v,y) in r and evidence[u]==v
                marks.append("valid")
        assert o["status"]==marks
        lower_payload=lower if arm in ("list","bits") else ({"edges":o["edges"]} if arm=="rebuild" else {"disabled":True})
        enc=lambda p:json.dumps(p,sort_keys=True,separators=(",",":")).encode()
        assert hashlib.sha256(enc(lower_payload)).hexdigest()==o["lower_runtime_sha"]
        assert len(enc(lower_payload))==o["lower_write"]==o["acquired"]["bytes"]
        assert len(enc(o["acquired"]["upper"]))==o["upper_write"]==o["terminal"]["bytes"]
        cost=Counter(marks)
        cost.update(lower_byte_count=o["lower_write"],upper_byte_count=o["upper_write"],paid=len(evidence),
                    restore_calls=o["acquired"]["node_calls"],denied=o["acquired"]["denied"],
                    scans_at_init=o["lower"]["scans"],scans_at_acquire=o["acquired"]["source_rescans"],
                    reverse_neg=o["strict_negative"],terminal_calls=o["terminal"]["apply_calls"])
        per[seed][arm]=cost
        total.setdefault(arm,Counter()).update(cost)
print(json.dumps(dict(status="pass",logical_exact=True,total=total,worlds=per),indent=2,sort_keys=True))
