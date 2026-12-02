import base64
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
from world import CHART,REVISIONS,seeded,revise,heldout,oracle_port,oracle_chart

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
ARMS=("candidate","ordinary","full","save-only")
IPC=dict(processes=0,to_child=0,from_child=0)
SRC="3f1c947a54afbb5ed24eb525f3a928ce58662110fa273c5b0ea9099bf2756af5"
ROUTINE=[[x,y] for x in range(8) for y in range(8)]
def enc(v):
    return json.dumps(v,sort_keys=True,separators=(",",":")).encode()


def write(p,s):
    raw=enc(s)
    p.write_bytes(raw)
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def one(a,doc=None,supply=None):
    outputs=[]
    def answer(msg):
        IPC["from_child"]+=len(enc(msg))+1
        if "ask" in msg:
            assert not outputs and supply is not None and set(msg)=={"ask"}
            reply=supply(msg["ask"])
            IPC["to_child"]+=len(enc(reply))+1
            return reply
        outputs.append(msg)
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    iso.child(a,answer,doc)
    assert len(outputs)==1
    return outputs[0]


def hashobj(z):
    return hashlib.sha256(enc(z)).hexdigest()


def run():
    ts=time.monotonic()
    # Freeze and instantiate independent rules and scoring keys before loading P0.
    topics={k:seeded(k) for k in REVISIONS}
    goals=heldout()
    raw=gzip.decompress(base64.b64decode((HERE.parent/"CL-DEV-001-P0/results/primary.json.gz.b64").read_bytes()))
    assert hashlib.sha256(raw).hexdigest()==SRC
    old=json.loads(raw)
    pos=old["worlds"]["positive"]; ability=pos["ability"]; start=old["facts"]
    assert pos["attempts"][0]["marks"]==["exact"]*8 and ability["source"]==pos["source"]["sha"]
    assert set(tuple(e[:2]) for e in start)=={(0,i) for i in range(8)}|{(1,i+10) for i in range(8)}
    assert ability["form"]==pos["fit"]["candidate"]
    common=dict(epoch=0,rows=start,form=ability["form"],lineage=hashobj(ability),
                operators={},evidence=[],rejected=[],materialized=None)
    worlds={}
    for name,chart in topics.items():
        versions=revise(start,name)
        certs=[]
        for ep,(prev,nxt) in enumerate(zip(versions,versions[1:]),1):
            changed=[i for i,(b,a) in enumerate(zip(prev[8:],nxt[8:],strict=True)) if b!=a]
            assert changed==list(REVISIONS[name][ep-1])
            certs.append(dict(old=ep-1,new=ep,complete=True,ids=changed) if name!="partial" else None)
        arms={}
        for arm in ARMS:
            # Clone exact bytes before adding a policy label; no other treatment differences at v0.
            state=json.loads(enc(common)); credit=0; ops=1; tape=[]; epochs=[]
            with tempfile.TemporaryDirectory(prefix="cl1-") as d:
                p,q=Path(d)/"state.json",Path(d)/"operation.json"
                initial=write(p,state)
                assert initial["sha"]==hashobj(common)
                state["arm"]=arm
                for ep,rows in enumerate(versions):
                    snapshot=write(p,state)
                    assert ops+2<=16384
                    ops+=2 # write two snapshots
                    operation={k:v for k,v in state.items() if k not in ("evidence","rejected")}
                    binding=write(q,operation)
                    result=one(dict(phase="apply",sha=binding["sha"],epoch=ep,
                                    remaining=16384-ops,routine=ROUTINE,goals=goals),q)
                    ops+=sum(result["ops"].values())+1 # mounted state restore
                    assert ops+len(ROUTINE)+len(goals)<=16384
                    ops+=len(ROUTINE)+len(goals) # independent external scoring
                    y=[oracle_port(rows,x)==z for x,z in ROUTINE]
                    expected=[oracle_chart(chart,rows,g,x,c) for g,x,c in goals]
                    core=["exact" if v==w else "wrong" for v,w in zip(result["core"],y,strict=True)]
                    conf=["refuse" if v is None else "exact" if v==w else "wrong"
                          for v,w in zip(result["pred"],expected,strict=True)]
                    epochs.append(dict(state=state,snapshot=snapshot,binding=binding,app=result,
                                       core=core,marks=conf,op_cumulative=ops))
                    if ep==2:
                        break
                    hints=REVISIONS[name][ep]
                    descriptor=dict(complete=name!="partial",ids=list(hints if name!="partial" else hints[:1]))
                    used=0; ask_tape=[]; recently=set()
                    def supply(req):
                        nonlocal credit,used
                        charge=100 if req==["over-limit"] else 2 if req==["proof"] else 1
                        if used+charge>20 or credit+charge>40:
                            assert req==["over-limit"]
                            ask_tape.append(dict(req=req,requested=charge,charged=0,used=used,cum=credit))
                            return dict(denied="budget")
                        assert tuple(req) not in recently
                        recently.add(tuple(req))
                        nxt=ep+1
                        if req==["proof"]:
                            assert descriptor["complete"] and descriptor["ids"]==list(hints)
                            assert certs[ep] is not None
                            reply=certs[ep]
                        elif len(req)==2 and req[0]=="verify" and 0<=req[1]<8:
                            reply=dict(version=nxt,row=versions[nxt][req[1]+8])
                        else:
                            kind,g,x,c=req
                            assert kind=="probe" and x in (0,1) and 0<=c<8 and 0<=g<len(CHART)
                            port=oracle_port(versions[nxt],x) if CHART[g][1] else x
                            u=(port+c)%8
                            assert [g,u] not in [e[:2] for e in state["evidence"]]
                            assert all(entry.get("value",{}).get("code")!=u or entry["req"][1]!=g
                                       for entry in ask_tape if entry["req"][0]=="probe")
                            reply=dict(code=u,value=chart[g][u])
                        used+=charge;credit+=charge
                        ask_tape.append(dict(req=req,requested=charge,charged=charge,used=used,cum=credit,value=reply))
                        return reply
                    change=one(dict(phase="release",sha=snapshot["sha"],epoch=ep+1,remaining=16384-ops,
                                    descriptor=descriptor,contracts=CHART),p,supply)
                    ops+=sum(change["ops"].values())+1
                    assert credit<=40 and used<=20 and ops<=16384
                    tape.append(dict(descriptor=descriptor,records=ask_tape,update=change,op_cumulative=ops))
                    state=change["state"]
            arms[arm]=dict(source=initial,epochs=epochs,transactions=tape,credits=credit,op_total=ops)
        worlds[name]=dict(versions=versions,charts=chart,authority_row_checks=8*len(certs),arms=arms)
    assert IPC["processes"]==60
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=worlds,source_sha=SRC,paid_origin=pos["source"],origin_object=ability,
                  common=common,routine=ROUTINE,goals=goals,ipc=IPC,
                  physical=dict(wall_s=time.monotonic()-ts,cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                                rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
