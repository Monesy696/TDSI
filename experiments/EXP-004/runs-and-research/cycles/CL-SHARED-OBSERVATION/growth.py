"""Frozen M02 experiment controller; workers receive only authorized windows, costs and anonymous data."""
from pathlib import Path
import json
import sqlite3
import sys
import tempfile
import time
import authority as a
from broker import Meter, encode

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
ARMS={"candidate":(False,True,False,False),"ordinary":(True,True,False,False),
      "save":(False,False,False,False),"full":(True,True,True,False),
      "masked":(False,True,False,True)}

def child(inp, snap, permit=None):
    messages=[]
    start=time.monotonic()
    def handle(msg):
        if msg["op"]=="teach" and permit:
            r=permit(msg["key"])
            messages.append(dict(request=msg,response=r))
            return r
        if msg["op"]=="submit":
            messages.append(msg)
            return
        raise RuntimeError("forbidden-phase-or-operation:"+str(msg.get("op")))
    iso.child(inp,handle,snap)
    assert messages[-1]["op"]=="submit" and len([m for m in messages if m.get("op")=="submit"])==1
    return dict(messages=messages,wall_s=time.monotonic()-start,
                input_bytes=len(encode(inp).encode()))

def main():
    tick,cc=time.monotonic(),time.process_time()
    panel,parts=a.load_panel()
    full,delta,producer=a.registry()
    result={}
    cost={}
    with tempfile.TemporaryDirectory(prefix="tdsi-growth-") as tmp:
        root = Path(tmp)
        snapshots={}
        for name,(ordinary,invest,pool,masked) in ARMS.items():
            t=time.process_time()
            observations,menus,subjects=a.inputs(panel,parts,full,masked)
            meter=Meter(root/(name+".sqlite"),full,delta,observations,epoch_cap=26,total_cap=78)
            cost[name]={"prep_process_cpu_s":time.process_time()-t,"precomputed_private_training_rows":len(observations)}
            run={}
            prior=None
            for e in (1,2,3):
                if e>1:
                    meter.advance(e)
                fk="full" if pool or e==1 else "delta"
                got=meter.release(e,fk,"publisher")
                assert got["status"]=="ok"
                msg=dict(mode="train",e=e,publication=got["records"],publication_receipt=got["receipt"],
                         ordinary=ordinary,invest=invest,menu=menus[e],panel=a.anonymous(panel,subjects[e]))
                r=child(msg,prior,lambda key:meter.release(e,"learn",key))
                state=r["messages"][-1]["object"]
                assert state["digest"]==a.sha({k:[l,h] for k,l,h in full[e,"publisher"]})
                path=root/(f"{name}-{e}.json")
                path.write_text(encode(state))
                snapshots[name,e]=prior=path
                run[e]=dict(train=r,publication=got,path_digest=a.sha(state),snapshot_bytes=path.stat().st_size)
            result[name]=dict(epochs=run,ledger=meter.statement(),meter_db_bytes=(root/(name+".sqlite")).stat().st_size)
        # No scored terminal work starts before all arms have finished learning.
        test_times={}
        for name in ARMS:
            for e in (1,2,3):
                old,new=a.tasks(e,parts[2])
                msg=dict(mode="terminal",e=e,old=old,new=new,panel=a.anonymous(panel,parts[2]))
                test=child(msg,snapshots[name,e])
                t=time.process_time()
                truth=a.score(panel,full[e,"publisher"],msg)
                test_times[f"{name}:{e}"]=time.process_time()-t
                result[name]["epochs"][e].update(terminal=test,expected=truth)
        # Direct removal of the lower source object: the new comparison cannot silently bypass it.
        bad=json.loads(snapshots["candidate",3].read_text())
        bad["epoch"]=0
        shadow = root/"old-version.json"
        shadow.write_text(encode(bad))
        old,new=a.tasks(3,parts[2])
        wrong=child(dict(mode="terminal",e=3,old=old,new=new,panel=a.anonymous(panel,parts[2])),shadow)
    assert all(v is None for v in wrong["messages"][-1]["object"].values())
    out=dict(arms=result,producer_sql_vm_callbacks=producer,prep=cost,evaluator_cpu_s=test_times,
             wrong_version_shadow=wrong, terminal_labels_after_all_training=True,source_hash=a.data.SHA,
             wall_s=time.monotonic()-tick,host_process_cpu_s=time.process_time()-cc,sqlite=sqlite3.sqlite_version)
    print(encode(out))
if __name__=="__main__":
    main()
