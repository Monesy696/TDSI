from pathlib import Path
import base64
import gzip
import hashlib
import json
import sys
import tempfile
import time
import sqlite3

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"CL-SHARED-OBSERVATION"))
from broker import Meter, encode
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
PREVIOUS=HERE.parent/"CL-SHARED-OBSERVATION"/"growth-results"
WORLDS=[("certain",[1,1],True,1,(0,1,1,1,0)),
        ("credible",[3,4],True,1,(1,1,0,1,1)),
        ("missing",[0,1],False,1,(1,0,1,0,0)),
        ("wrong-version",[1,1],True,2,(0,0,1,1,1))]
POLICIES=("candidate","ordinary","immediate")

def sha(b):
    return hashlib.sha256(b).hexdigest()
def snapshot():
    raw=gzip.decompress(base64.b64decode(b"".join(f.read_bytes() for f in sorted(PREVIOUS.glob("primary.json.gz.b64.part*")))))
    sums=dict(reversed(line.split()) for line in (PREVIOUS/"SHA256SUMS").read_text().splitlines())
    assert sha(raw)==sums["primary.json"]
    x=json.loads(raw)["arms"]
    states=[v["epochs"]["1"]["train"]["messages"][-1]["object"] for v in x.values()]
    assert all(s==states[0] for s in states)
    d=sha(encode(states[0]).encode())
    assert d=="df92f57146269f4b990eda4f015ee9e94673679a04cd2fa65e3a2eb08a0831f8"
    return d

def main():
    start=time.monotonic()
    cpu=time.process_time()
    parent=snapshot()
    raw={}
    with tempfile.TemporaryDirectory(prefix="tdsi-delayed-check-") as tmp:
        dr=Path(tmp)
        for world,q,allowed,version,secret in WORLDS:
            x,y,r1,r2,imm=secret
            raw[world]={}
            for arm in POLICIES:
                private={(1,"A"):[[r1,r2]],(1,"I"):[imm]}
                if allowed:
                    private[2,"B"]=[[x^r1,y^r2]]
                meter=Meter(dr/(world+"-"+arm+".db"),{},{},private,epoch_cap=1,total_cap=2)
                snap=None
                stages=[]
                for e in (1,2):
                    if e>1:
                        meter.advance(e)
                    logs=[]
                    def handle(msg):
                        if msg["op"]=="submit":
                            logs.append(msg)
                            return
                        assert msg["op"]=="buy"
                        r=meter.release(e,"learn",msg["key"])
                        logs.append(dict(request=msg,response=r))
                        return r
                    v=1 if e==1 else version
                    public=dict(policy=arm,stage=e,model_q=q,parent=parent,version=v,
                                menu=["A","I"] if e==1 else ["B"] if allowed else [])
                    iso.child(public,handle,snap)
                    assert logs[-1]["op"]=="submit"
                    stages.append(logs)
                    if e==1:
                        snap=dr/(world+"-"+arm+".json")
                        snap.write_text(encode(logs[-1]["state"]))
                        assert snap.stat().st_size<=1024
                expired=meter.release(2,"learn","A")
                assert expired=={"status":"menu"}
                raw[world][arm]=dict(stages=stages,ledger=meter.statement(),expired_read=expired,
                                     snapshot_bytes=snap.stat().st_size)
    # Independent target is exposed in the journal only after workers have all exited.
    answers={w:{"x":s[0],"y":s[1],"i":s[4]} for w,_,_,_,s in WORLDS}
    print(encode(dict(worlds=raw,terminal_truth=answers,parent=parent,sqlite=sqlite3.sqlite_version,
                      wall_s=time.monotonic()-start,host_cpu_s=time.process_time()-cpu)))
if __name__=="__main__":
    main()
