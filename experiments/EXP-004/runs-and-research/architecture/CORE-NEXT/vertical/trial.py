import sys,sqlite3,json,subprocess,re,tempfile,hashlib
from pathlib import Path
from contract import EPOCH,LIMIT,SOURCE,wire,sha,fold
HERE=Path(__file__).resolve().parent
def content():
    raw=Path(SOURCE).read_bytes(); links=set()
    for line in raw.decode().splitlines():
        if not line or line.startswith("#"):continue
        parts=line.split(":")
        if len(parts)==3 and re.fullmatch(r"\*\.[A-Za-z0-9_+-]+",parts[2]):
            links.add((parts[1],parts[2][2:]))
    return dict(source=hashlib.sha256(raw).hexdigest(),length=len(raw)),sorted(links)
class Ledger:
    def __init__(self,p,limit):
        self.sql=sqlite3.connect(p);self.limit=limit
        self.sql.execute("create table event (seq integer primary key, item text not null)")
    def log(self,op,asked=0,**ann):
        with self.sql:
            self.sql.execute("begin immediate")
            pre=sum(x["charged"] for x in self.history())
            ok=pre+asked<=self.limit
            row=dict(op=op,asked=asked,charged=asked if ok else 0,before=pre,after=pre+asked*ok,ok=ok,**ann)
            self.sql.execute("insert into event(item) values(?)",(wire(row).decode(),))
        return ok
    def history(self):return [json.loads(r[0]) for r in self.sql.execute("select item from event order by seq")]
def run_child(task,req):
    return json.loads(subprocess.check_output([sys.executable,str(HERE/"learner.py"),task],
                       input=wire(req),timeout=5))
def buy(ledger,rows,ep):
    r=dict(rows=rows,digest=sha(rows),part=ep)
    return r if ledger.log("receipt",len(wire(r)),stage=ep,digest=r["digest"]) else None
def run(p):
    src,all_=content()
    train=[v for v in all_ if fold(v[1]) in (0,1)]
    held=[v for v in all_ if fold(v[1]) in (2,3)]
    L=Ledger(p/"trace.sqlite",LIMIT)
    t=buy(L,train,"development");assert t
    prep=run_child("prepare",dict(receipt=t)); imp=prep["impl"];bind=sha(imp)
    L.log("formed",artifact=bind)
    attest=json.loads(subprocess.check_output([sys.executable,str(HERE/"certify.py")],
        input=wire(dict(prepared=prep,rows=t["rows"])),timeout=5))
    assert attest["bind"]==bind
    L.log("grant",artifact=bind,epoch=EPOCH,attestation=attest)
    est=run_child("nominate",dict(receipt=t,impl=imp,grant=bind));assert est["proposal"]
    p0=est["proposal"]
    P=p/"sealed-proposal.json";P.write_bytes(wire(p0));s=sha(p0)
    L.log("seal",artifact=s)
    assert sha(json.loads(P.read_bytes()))==s
    H=buy(L,held,"after-proposal");assert H
    def invoke(proposal,epoch,blind=False):
        events=L.history()
        active=[x["op"] for x in events if x.get("artifact")==bind and x["op"] in ("grant","revoke")][-1]
        allow=epoch==EPOCH and proposal["depends"]==bind and (active=="grant" or blind)
        L.log("call",artifact=proposal["depends"],allowed=allow,forced_diagnostic=blind)
        if not allow:return None
        return run_child("execute",dict(receipt=H,impl=imp,proposal=proposal,grant=bind))
    result=invoke(p0,EPOCH)
    vbad=invoke(p0,"old-epoch")
    fake=dict(p0,depends="bad-lineage");dbad=invoke(fake,EPOCH)
    wrong=invoke(dict(p0,cardinality="first"),EPOCH,True)
    L.log("revoke",artifact=bind,epoch=EPOCH,cause="injected-scope-change")
    denied=invoke(p0,EPOCH)
    # The candidate never receives the judge's outcome. Compare a deliberately
    # vacuous scope and wrong program only in the assessor after this exits.
    low=Ledger(p/"negative.sqlite",len(wire(t)))
    assert buy(low,train,"development")
    assert buy(low,held,"after-proposal") is None
    summary=L.history();assert summary==Ledger_view(p/"trace.sqlite")
    return dict(source=src,dev_count=len(train),sealed=s,learn=est,result=result,forced_wrong=wrong,
        negative=dict(wrong_epoch=vbad,wrong_dependency=dbad,revoked=denied,vacuous_scope=[next(iter(result["outputs"]))]),
        ledger=summary,short_cap=low.limit,short_ledger=low.history(),normal_cap=LIMIT)
def Ledger_view(p):
    with sqlite3.connect(p) as q:
        return [json.loads(x[0]) for x in q.execute("select item from event order by seq")]
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as p:print(wire(run(Path(p))).decode())
