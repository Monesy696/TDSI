"""Independent exhaustive finite closure and all-budget reconstruction."""
from collections import Counter
import json
import sys
from pathlib import Path

a,b=[json.loads(Path(x).read_text()) for x in sys.argv[1:]]
for z in (a,b): del z["physical"]
assert a==b and a["negative"]==["stale denied"]
summary={}
worlds={}
for seed,arms in a["worlds"].items():
    assert arms["dependency"]==arms["ordinary"]
    worlds[seed]={}
    for k,chain in arms.items():
        records={}
        paid=0
        c=Counter()
        for t,z in enumerate(chain):
            stage=Counter()
            for tag,x,v,epoch,y in z["events"]:
                if tag=="use":
                    assert v==0 and records[x,v]==(epoch,y) and epoch==z["epoch"][x]
                else:
                    records[x,v]=(epoch,y)
                stage[tag,v]+=1
            reads=sum(n for (tag,v),n in stage.items() if tag=="read")
            paid+=reads
            assert reads==z["paid_stage"]<=(20,10,10)[t] and paid==z["paid_total"]<=40
            assert [[x,v,e,y] for (x,v),(e,y) in sorted(records.items())]==z["snapshot"]
            assert all(e==z["epoch"][x] for (x,v),(e,y) in records.items() if v==0)
            for root in range(20):
                reach={root}
                for _ in range(6):
                    reach|={dest for (src,_),(_,dest) in records.items() if src in reach}
                assert set(z["policy"][str(root)])==set(map(str,reach-{root}))
                for end,string in z["policy"][str(root)].items():
                    pos=root
                    for v in string: pos=records[pos,int(v)][1]
                    assert pos==int(end) and len(string)<=6
            assert "wrong" not in z["score"].values()
            for task,status in z["score"].items():
                x,y=task.split(":")
                assert status==("valid" if y in z["policy"][x] else "refused")
            if t:
                c["checks"]+=stage["read",0]
                c["reused"]+=stage["use",0]
                c["new_reads"]+=stage["read",t]
                c["unused"]+=10-reads
        c.update(Counter(z["score"].values()))
        c["all_paid"]+=paid
        worlds[seed][k]=c
        summary.setdefault(k,Counter()).update(c)
print(json.dumps(dict(verified=True,same_evidence_independent_closure=True,exact_replay=True,
                     summary=summary,worlds=worlds),indent=2,sort_keys=True))
