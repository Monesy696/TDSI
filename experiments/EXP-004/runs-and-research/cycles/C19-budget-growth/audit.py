"""Check ledger, learned operator certificates and all external executions."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def seal(o):
    b=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(b).hexdigest(),size=len(b))


def evalchart(swap,mask,x):
    a=x//2
    b=x%2
    v=2*b+a if swap else 2*a+b
    return v^mask


def chart(g,k):
    val=evalchart(g%2,(3*g+1)%4,k)
    return val^int(g in (2,6) and k==3)


def analyse(a,b):
    assert all(a[i]==b[i] for i in ("worlds","ipc","routine","goals","source_sha"))
    assert a["ipc"]["processes"]==40
    metrics={}
    for name,w in a["worlds"].items():
        out={}
        for arm,tr in w["arms"].items():
            c=0; tape={}; p=[]; terminal=[]; costs=Counter(); previous=set()
            assert len(tr["ledgers"])==2 and len(tr["epochs"])==3
            for epoch,log in enumerate(tr["epochs"]):
                state=log["state"]
                assert seal(state)==log["meta"]
                assert state["epoch"]==epoch
                runtime={k:state[k] for k in ("epoch","lower","offset","charts")}
                assert seal(runtime)==log["bound"] and log["application"]["read_bytes"]==log["bound"]["size"]
                costs["state_write"]+=log["meta"]["size"];costs["runtime_write"]+=log["bound"]["size"]
                costs["runtime_read"]+=log["application"]["read_bytes"]
                costs["terminal_core_calls"]+=log["application"]["core_calls"]
                lo=w["tables"][epoch]; phase=Counter()
                assert state["lower"]==lo
                dataset={}
                for (g,k),value in tape.items():
                    dataset.setdefault(g,{})[k]=value
                operators={}
                rejected=[]
                for g,z in dataset.items():
                    if len(z)==4:
                        matches=[(s,k) for s,k in itertools.product((0,1),range(4))
                                 if all(evalchart(s,k,x)==z[x] for x in range(4))]
                        if len(matches)==1:
                            operators[str(g)]=list(matches[0])
                        else:
                            rejected.append(g)
                assert state["charts"]==operators
                assert state["observations"]==[[g,k,val] for (g,k),val in tape.items()]
                def core(x,y,z):
                    return lo[x][y]^z^state["offset"]
                assert log["application"]["core"]==[core(*r) for r in a["routine"]]
                now=set()
                for i,(r,outcome,mark) in enumerate(zip(a["goals"],log["application"]["output"],log["marks"],strict=True)):
                    g,x,y,z=r
                    expected=chart(g,core(x,y,z)) if str(g) in operators else None
                    assert outcome==expected and mark==("exact" if expected is not None else "refuse")
                    assert expected is None or g not in (2,6)
                    phase[mark]+=1
                    if mark=="exact":
                        now.add(i)
                assert previous<=now
                terminal.append(dict(phase,core_exact=64,formed_groups=sorted(operators),rejected=sorted(rejected),
                                     newly=len(now-previous),lost=len(previous-now)))
                previous=now
                if epoch==2:
                    break
                r=tr["ledgers"][epoch]; next_state=r["result"]; s=0; l=Counter(); chart_start=len(tape)
                routine_keys=[]; checked=[]
                for entry in r["observed"]:
                    kind,*q=entry["q"]
                    if kind=="limit":
                        assert entry["requested"]==25 and entry["charge"]==0
                        l["denied"]+=1
                    else:
                        assert entry["requested"]==entry["charge"]==1
                        s+=1;c+=1
                        l[kind]+=1
                        if kind=="receipt":
                            assert entry["value"]=={"valid":True}
                            checked.append(kind)
                        elif kind=="partition":
                            assert entry["value"]=={"affected":w["changed"][epoch]}
                            checked.append(kind)
                        elif kind=="core":
                            assert entry["value"]["value"]==w["tables"][epoch+1][q[0]][q[1]]
                            routine_keys.append(tuple(q))
                        else:
                            assert kind=="chart" and tuple(q) not in tape
                            assert tuple(q)==divmod(len(tape),4)
                            assert entry["value"]["value"]==chart(*q)
                            tape[tuple(q)]=entry["value"]["value"]
                    assert s==entry["phase_spent"] and c==entry["cumulative"] and s<=24 and c<=48
                scoped=2+4*len(w["changed"][epoch])<16 and arm!="fresh"
                assert next_state["scope_used"]==scoped
                rset=w["changed"][epoch] if scoped else range(4)
                assert routine_keys==list(itertools.product(rset,range(4)))
                assert checked==(["receipt","partition"] if scoped else [])
                assert r["phase_spent"]==s and r["cumulative"]==c and l["denied"]==1
                assert l["chart"]==len(tape)-chart_start
                assert l["chart"]==min(32-chart_start,8 if arm=="save-only" else 24-l["core"]-len(checked))
                assert next_state["core_cost"]==l["core"]+len(checked)
                assert next_state["state"]==tr["epochs"][epoch+1]["state"]
                costs["release_read"]+=next_state["read_bytes"]
                p.append(dict(l,spent=s,cum=c))
            assert tr["total"]==c
            out[arm]=dict(ledger=p,terminal=terminal,total=c,costs=costs)
        assert out["scoped"]==out["ordinary"] or (
            out["scoped"]["ledger"]==out["ordinary"]["ledger"] and out["scoped"]["terminal"]==out["ordinary"]["terminal"])
        metrics[name]=out
    return dict(metrics=metrics,logical_replay_equal=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(path)) for path in sys.argv[1:])),indent=2,sort_keys=True))
