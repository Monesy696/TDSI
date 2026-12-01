from hashlib import sha256
import json,os,sys
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from contract import FRAME,CAP,IDS,ARMS,OLD,NEW,wire
from solver import produce,call

def persist(dst,o):
    buf=wire(o)
    with dst.open("wb") as f:
        f.write(buf);f.flush();os.fsync(f.fileno())
    out=dst.read_bytes()
    assert sha256(out).digest()==sha256(buf).digest()
    return json.loads(out),len(out),sha256(out).hexdigest()
def run(w,arm,d):
    spent=0;log=[]
    service=Path(__file__).with_name("native_service.py")
    def buy(p,k):
        nonlocal spent
        before=spent
        invoke=spent+FRAME.size<=CAP
        b=check_output([sys.executable,str(service),w,str(p),k],timeout=5) if invoke else b""
        assert len(b) in (0,FRAME.size)
        spent+=len(b)
        log.append([p,k,before,spent,invoke,b.hex() or None])
        return b
    k=("old-outer","old-inner")
    common=[buy(0,r) for r in k]
    assert [FRAME.unpack(p)[:2] for p in common]==[(1,1),(2,1)]
    old_arm="ordinary-exact" if arm=="ordinary-exact" else "reinvest"
    snapshot,old_bytes,old_sha=persist(d/"approved.json",dict(
        epoch=1,node=produce(*common,old_arm),trace=[x.hex() for x in common]))
    old_before=call(snapshot["node"],OLD)
    if arm=="full-review":
        assert [buy(1,r).hex() for r in k]==snapshot["trace"]
    assert not buy(1,"new-inner")
    pending={};pend_bytes=0;pend_sha=None
    if arm!="reuse-only":
        x=buy(2,"new-outer")
        if x:
            pending,pend_bytes,pend_sha=persist(d/"pending.json",dict(outer=x.hex()))
        y=buy(3,"new-inner")
        if y:pending["inner"]=y.hex()
    pack=[bytes.fromhex(pending.get(s,"")) for s in ("outer","inner")]
    valid=bool(all(pack) and [FRAME.unpack(b)[:2] for b in pack]==[(1,2),(2,2)])
    new=produce(*pack,arm) if valid else None
    new_bytes=0;new_sha=None
    if new is not None:new,new_bytes,new_sha=persist(d/"published.json",new)
    return dict(old_before=old_before,old_after=call(snapshot["node"],OLD),new=call(new,NEW),
          old_node=snapshot["node"],new_node=new,spent=spent,receipt_log=log,epoch_ok=valid,
          process_calls=sum(v[4] for v in log),state_io=[old_bytes,pend_bytes,new_bytes],
          state_sha=[old_sha,pend_sha,new_sha])
if __name__=="__main__":
    with TemporaryDirectory() as t:
        print(wire({w:{a:run(w,a,Path(t)) for a in ARMS} for w in IDS}).decode())
