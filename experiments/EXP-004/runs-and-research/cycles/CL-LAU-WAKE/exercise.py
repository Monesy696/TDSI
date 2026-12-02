from pathlib import Path
import json
import sys
import tempfile
import time
from wake_gate import seed, reopen_and_dispatch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"CL-SHARED-OBSERVATION"))
from broker import Meter

def main():
    wall,cpu=time.monotonic(),time.process_time()
    prefixes=[dict(k=k,port=p,scope=s,until=e) for k,p,s,e in
              [("alpha","A","v1",5),("beta","A","v1",6),("gamma","B","v1",3),("omega","B","v0",6)]]
    events=[dict(id=i,port=p,scope=s,when=w) for i,p,s,w in
            [("on","A","v1",2),("irrelevant","C","v1",3),("late","B","v1",4),("wrong","A","v2",4)]]
    # The last event is a fault fixture attached to an already paid publication; no new label is accessed.
    source={ (1,r["k"]):[r] for r in prefixes }
    for i,row in enumerate(events[:3]):
        source[2,row["id"]]=[row]
    source.update({(2,k+"+on"):[{"relation":k,"port":"A","scope":"v1","observation":v}]
                   for k,v in [("alpha",11),("beta",18)]})
    out={}
    with tempfile.TemporaryDirectory(prefix="tdsi-wake-gate-") as tmp:
        root=Path(tmp)
        for arm in ("candidate","ordinary","rebuild"):
            store=root/(arm+"-handler.sqlite"); broker=root/(arm+"-broker.sqlite")
            m=Meter(broker,{},{},source,epoch_cap=6,total_cap=9)
            paid=[m.release(1,"learn",r["k"]) for r in prefixes]
            st=time.process_time()
            seed(store,arm,paid)
            setup=time.process_time()-st
            m.advance(2)
            log=[]
            original=None
            for e in events:
                if e["id"]=="wrong":
                    delivery=e
                    mref="injected-wrong-version-control"
                else:
                    issued=m.release(2,"learn",e["id"])
                    assert issued["status"]=="ok"
                    delivery,=issued["records"]
                    mref=issued["receipt"]
                    if e["id"]=="on":
                        original=delivery
                dispatch=reopen_and_dispatch(store,arm,delivery,lambda k:m.release(2,"learn",k+"+"+delivery["id"]))
                log.append({"event":delivery,"event_receipt":mref,"dispatch":dispatch})
                if e["id"]=="on":
                    duplicate=reopen_and_dispatch(store,arm,original,lambda _: (_ for _ in ()).throw(AssertionError("duplicate purchased")))
                    log.append({"event":original,"event_receipt":mref,"dispatch":duplicate})
            out[arm]={"prefix_issues":paid,"events":log,"statement":m.statement(),"sqlite_bytes":store.stat().st_size,"seed_cpu_s":setup}
    print(json.dumps({"arms":out,"host_cpu_s":time.process_time()-cpu,"wall_s":time.monotonic()-wall},sort_keys=True))
if __name__=="__main__":
    main()
