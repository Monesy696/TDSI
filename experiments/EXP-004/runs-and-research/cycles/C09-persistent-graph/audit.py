"""Second implementation of frozen graph execution over solely recorded observations."""
from collections import Counter
from pathlib import Path
import json
import sys

p,q=[json.loads(Path(a).read_text()) for a in sys.argv[1:3]]
for d in (p,q): del d["physical"]
assert p==q
assert p["rejected"]==["scope","duplicate","scope","budget"]
t={}
total=0
for seed,arms in p["instances"].items():
    assert arms["quotient"]==arms["ordinary_scc"]
    t[seed]={}
    for arm,series in arms.items():
        prev=[]
        marks=[]
        n_ret=[]
        for phase,d in enumerate(series):
            log=d["snapshot"]
            assert log[:len(prev)]==prev
            fresh=log[len(prev):]
            assert len(fresh)==(20,4,4)[phase] and all(x[1]==phase for x in fresh)
            total+=len(fresh)
            k={(i,str(a)):j for i,a,j in log}
            assert len(k)==len(log)
            for s,g in d["policy"].items():
                for e,plan in g.items():
                    x=int(s)
                    assert len(plan)<=6
                    for a in plan: x=k[x,a]
                    assert x==int(e)
            status={}
            for sg in d["checkpoint_score"]:
                s,g=sg.split(":")
                sol=d["policy"][s].get(g)
                status[sg]="valid" if sol is not None else "refused"
            assert status==d["checkpoint_score"]
            n_ret.append(Counter(status.values()))
            marks.append({k for k,v in status.items() if v=="valid"})
            prev=log
        t[seed][arm]=dict(checkpoints=n_ret,added_B3_vs_B1=len(marks[2]-marks[0]),
                           lost_B3_vs_B1=len(marks[0]-marks[2]))
assert total==p["paid_observations"]
print(json.dumps(dict(status="pass",cost=total,logical_exact=True,ordinary_equal=True,worlds=t),sort_keys=True,indent=2))
