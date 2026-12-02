"""Independent finite contract recount and recovery verification."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def seal(o):
    b=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(size=len(b),sha=hashlib.sha256(b).hexdigest())


def truth(f,g,h):
    return int("".join(str((int(a)+int(b)+int(c))%2) for a,b,c in zip(
        f"{f:03b}",f"{g:03b}",f"{h:03b}",strict=True)),2)


def audit(a,b):
    assert all(a[k]==b[k] for k in ("worlds","source_sha","ipc"))
    assert a["ipc"]["processes"]==40
    expected_templates=list(itertools.product(("full","low","independent"),range(8),range(8),range(8)))
    all_results={}
    costs={}
    for name,w in a["worlds"].items():
        base=w["lower"][-1]
        extra=w["upper"][-1]
        changed=w["mask"]
        v0=[(y+base)%8 for y in range(8)]
        v1=[truth(v,changed,0) for v in v0]
        assert w["old"]==v0 and w["observed"]==[list(x) for x in enumerate(v1)]
        same=[(x-y)%2==0 for x,y in zip(v0,v1,strict=True)]
        assert w["equality"]==[[x] for x in same]
        # Prove that the masked consumer is genuinely interdependent, not constant.
        for role in range(3):
            groups={}
            for x,y,z in itertools.product(range(8),repeat=3):
                item=(x,y,z)
                key=item[:role]+item[role+1:]
                groups.setdefault(key,set()).add(truth((x+y+base)%8,z,extra)%2)
            assert any(len(values)>1 for values in groups.values())
        world={}
        for arm,q in w["arms"].items():
            subs={}
            cost=Counter()
            for epoch in range(3):
                state=q["states"][epoch]
                rec=q["applications"][epoch]
                assert state["meta"]==seal(state["state"])
                assert rec["actual"]["read_bytes"]==state["meta"]["size"]
                assert state["state"]["epoch"]==epoch and state["state"]["scope"]==w["scope"]
                assert state["state"]["lower"]==w["lower"] and state["state"]["upper"]==w["upper"]
                cost["serialized_bytes_written"]+=state["meta"]["size"]
                cost["application_bytes_read"]+=rec["actual"]["read_bytes"]
                cost["lower_application_calls"]+=rec["actual"]["lower_calls"]
                if epoch==0:
                    h=q["transitions"][0]
                    assert h["examined"]==(8 if arm in ("semantic","ordinary") else 0)
                    assert h["read_bytes"]==state["meta"]["size"]
                    assert h["state"]==q["states"][1]["state"]
                    cost["proof_rows_inspected"]+=h["examined"]
                    cost["transition_bytes_read"]+=h["read_bytes"]
                elif epoch==1:
                    h=q["transitions"][1]
                    assert h["fitted_rows"]==(0 if arm=="stale" else 8)
                    assert h["read_bytes"]==state["meta"]["size"]
                    assert h["state"]==q["states"][2]["state"]
                    assert h["state"]["patch"]==(None if arm=="stale" else v1)
                    cost["repair_rows_used"]+=h["fitted_rows"]
                    cost["transition_bytes_read"]+=h["read_bytes"]
                counts={}
                ans=rec["actual"]["answers"]
                assert len(ans)==1538 and ans[-2:]==["denied"]*2
                for i,((kind,x,y,z),got,status,claim) in enumerate(zip(expected_templates,
                    ans[:-2],rec["status"],w["reference"][str(epoch)],strict=True)):
                    base_u=(x+y+base)%8
                    u=v1[y] if epoch and x==0 else base_u
                    def output(v):
                        if kind=="independent":
                            return (y+z)%8
                        ans=truth(v,z,extra)
                        return ans if kind=="full" else ans%2
                    assert output(u)==claim
                    refuse=(epoch==1 and x==0 and kind!="independent" and arm!="stale" and
                        (kind=="full" or arm=="conservative" or not same[y]))
                    predicted=None if refuse else output(base_u if arm=="stale" else u)
                    assert got==predicted
                    verdict="refuse" if got is None else "exact" if got==claim else "wrong"
                    assert status==verdict
                    counts.setdefault(kind,{}).setdefault("x0" if x==0 else "other",Counter())[verdict]+=1
                subs[str(epoch)]=counts
            costs.setdefault(name,{})[arm]=cost
            world[arm]=subs
        assert world["semantic"]==world["ordinary"]
        all_results[name]=world
    return dict(worlds=all_results,costs=costs,logical_replay_equal=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(audit(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
