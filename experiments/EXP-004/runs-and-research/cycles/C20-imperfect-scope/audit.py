"""Reconstruct paid state and review every verdict without importing the learner."""
import hashlib
import itertools
import json
import sys
from collections import Counter


def seal(obj):
    s=json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
    return dict(size=len(s),sha=hashlib.sha256(s).hexdigest())


def encode(value,swap,mask):
    return (2*(value%2)+value//2 if swap else value)^mask


def chart(group,value):
    return encode(value,group%2,(group*3+1)%4)^int(group in (2,6) and value==3)


def mark(value,truth):
    return "refuse" if value is None else "exact" if value==truth else "wrong"


def analyse(a,b):
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    assert a["ipc"]["processes"]==60
    worlds=a["worlds"]; keys=list(itertools.product(range(4),repeat=2))
    assert list(worlds)==["caught","clean","missed"]
    assert a["routine"]==[list(k)+[z] for k in keys for z in range(4)]
    assert a["goals"]==[[g,j,(g+j)%4,(g+2*j+1)%4] for g in range(8) for j in range(4)]
    metrics={}
    for name,w in worlds.items():
        t=w["tables"]; absent={"clean":None,"caught":[2,0],"missed":[3,3]}[name]
        assert w["hidden"]==absent and w["reported"]==[[0],[1]]
        for n in (1,2):
            for i,j in keys:
                assert t[n][i][j]==(t[n-1][i][j]+n*(i==n-1 or [i,j]==absent))%4
        metrics[name]={}
        for arm,tr in w["arms"].items():
            seen={}; table=[r[:] for r in t[0]]; live=set(keys); c=0
            e=[]; l=[]; prev=set(); io=Counter()
            off=tr["epochs"][0]["state"]["offset"]
            assert len(tr["epochs"])==3 and len(tr["ledgers"])==2
            for epoch,log in enumerate(tr["epochs"]):
                st=log["state"]; app=log["application"]
                ops={}
                for g in range(8):
                    if all((g,x) in seen for x in range(4)):
                        matches=[[s,k] for s in (0,1) for k in range(4)
                                 if all(encode(x,s,k)==seen[g,x] for x in range(4))]
                        if len(matches)==1:
                            ops[str(g)]=matches[0]
                assert st==dict(arm=arm,epoch=epoch,lower=table,offset=off,charts=ops,
                                observations=[[g,x,v] for (g,x),v in seen.items()],
                                certified=[[int((i,j) in live) for j in range(4)] for i in range(4)])
                runtime={k:st[k] for k in ("epoch","lower","offset","charts","certified")}
                assert log["meta"]==seal(st) and log["bound"]==seal(runtime)
                assert app["read_bytes"]==log["bound"]["size"]
                io["snapshot_bytes_written"]+=log["meta"]["size"]+log["bound"]["size"]
                io["snapshot_bytes_read"]+=app["read_bytes"]
                io["terminal_core_calls"]+=app["core_calls"]
                actual_core=lambda x,y,z: table[x][y]^z^off if (x,y) in live else None
                truth=lambda x,y,z: t[epoch][x][y]^z^off
                expected_core=[actual_core(*q) for q in a["routine"]]
                expected_goals=[]
                for g,x,y,z in a["goals"]:
                    v=actual_core(x,y,z); op=ops.get(str(g))
                    expected_goals.append(None if v is None or op is None else encode(v,*op))
                assert app["core"]==expected_core and app["output"]==expected_goals
                assert app["core_calls"]==64+sum(str(g) in ops for g,*_ in a["goals"])
                cm=[mark(v,truth(*q)) for v,q in zip(app["core"],a["routine"],strict=True)]
                gm=[mark(v,chart(g,truth(x,y,z))) for v,(g,x,y,z) in zip(app["output"],a["goals"],strict=True)]
                assert all(g not in (2,6) for g,x,y,z in a["goals"] if str(g) in ops)
                assert log["core_marks"]==cm and log["marks"]==gm
                now={i for i,m in enumerate(gm) if m=="exact"}
                e.append(dict(core=Counter(cm),goals=Counter(gm),newly=len(now-prev),lost=len(prev-now),certified_charts=len(ops)))
                prev=now
                if epoch==2:
                    break
                tx=tr["ledgers"][epoch]; ret=tx["result"]
                met=[]; paid=[]; spent=0; ct=0; denied=0
                witnessed=False; before=[r[:] for r in table]
                for rec in tx["observed"]:
                    typ,*q=rec["q"]
                    if typ=="limit":
                        assert rec["requested"]==25 and rec["charge"]==0 and rec is tx["observed"][-1]
                        denied+=1
                    else:
                        assert rec["charge"]==rec["requested"]==1
                        spent+=1;c+=1
                        if typ=="receipt":
                            assert rec["value"]==dict(valid=True);met.append(typ)
                        elif typ=="partition":
                            assert rec["value"]==dict(reported=[epoch],complete=False);met.append(typ)
                        elif typ=="core":
                            i,j=q
                            assert (i,j) not in paid
                            paid.append((i,j));v=t[epoch+1][i][j]
                            assert rec["value"]==dict(value=v)
                            table[i][j]=v
                            if (i,j) in [(2,0),(3,0)] and arm in ("sampled","verified") and before[i][j]!=v:
                                witnessed=True
                        else:
                            assert typ=="chart" and tuple(q)==divmod(len(seen),4)
                            assert rec["value"]==dict(value=chart(*q))
                            seen[tuple(q)]=rec["value"]["value"];ct+=1
                    assert rec["phase_spent"]==spent<=24 and rec["cumulative"]==c<=48
                claimed=[k for k in keys if k[0]==epoch]
                if arm=="fresh":
                    want=keys; assert not met
                elif arm=="blind":
                    want=claimed; assert met==["receipt","partition"]
                else:
                    probes=claimed+[(2,0),(3,0)]
                    want=probes+([k for k in keys if k not in probes][:8] if name=="caught" else [])
                    assert witnessed==(name=="caught") and met==["receipt","partition"]
                assert paid==want and ret["caught"]==witnessed
                live=set(keys) if arm in ("blind","sampled") and not witnessed else set(paid)
                assert spent==tx["phase_spent"] and c==tx["cumulative"] and denied==1
                assert tx["result"]["state"]==tr["epochs"][epoch+1]["state"]
                val=len(paid)+len(met)
                assert ct==min(32-(len(seen)-ct),24-val) and ct>=8
                assert ret["core_cost"]==val and ret["new_charts_observations"]==ct and spent==val+ct
                assert ret["read_bytes"]==log["meta"]["size"]
                io["snapshot_bytes_read"]+=ret["read_bytes"]
                l.append(dict(validation=val,exploration=ct,spent=spent,cumulative=c,caught=witnessed))
            assert c==tr["total"]
            metrics[name][arm]=dict(epochs=e,ledger=l,io=io)
    for arm in ("blind","sampled","verified"):
        u,v=(worlds[k]["arms"][arm] for k in ("clean","missed"))
        assert u["ledgers"]==v["ledgers"]
        assert [x["application"] for x in u["epochs"]]==[x["application"] for x in v["epochs"]]
    assert all(not e["core"]["wrong"] and not e["goals"]["wrong"]
               for cases in metrics.values() for arm in ("fresh","verified") for e in cases[arm]["epochs"])
    assert metrics["missed"]["sampled"]["epochs"][2]["core"]["wrong"]==4
    return dict(metrics=metrics,two_world_observational_equivalence=True,independent_people_confirmation=False,
                physical=[a["physical"],b["physical"]],ipc=a["ipc"])


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
