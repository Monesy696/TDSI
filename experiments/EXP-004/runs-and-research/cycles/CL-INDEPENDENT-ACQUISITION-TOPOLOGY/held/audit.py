import json,sys,struct
from collections import Counter
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from spec import cases,KINDS,ARMS,CAP,RELEASE,wire
def true(k,win):
    tz=ZoneInfo(k);s=set()
    for a,b in win:
        for t in range(a,b):
            civil=datetime.fromtimestamp(t,timezone.utc).replace(tzinfo=None)
            for fold in (0,1):
                u=civil.replace(tzinfo=tz,fold=fold).astimezone(timezone.utc)
                if u.astimezone(tz).replace(tzinfo=None)==civil:s.add(int(u.timestamp()))
    return s
def expand(z):
    if z is None:return None
    assert all(a<b for a,b in z)
    assert all(x[1]<y[0] for x,y in zip(z,z[1:]))
    return {t for a,b in z for t in range(a,b)}
def run(r):
    total={a:Counter() for a in ARMS}; rows={}; sizes=Counter()
    for k,(rg,a,b) in cases().items():
        rec=r["runs"][k];assert rec["pair"]==[a,b]
        assert rec["old_before"]==rec["old_after"]
        assert expand(rec["old_before"]["utc"])==true(a,rec["old_windows"])
        rows[k]={}
        for label in KINDS:
            z=rec["worlds"][label];p=z["projection"]; first=true(a,z["A"])
            expected=first&true(b,z["B"])
            assert expand(p["utc"])==first
            assert p["disagreement"]==(p["utc"]!=p["first_offset_utc"])
            sizes[str(len(expected))]+=1
            t0=rec["A_receipt"]["cost"];assert t0==len(bytes.fromhex(rec["A_receipt"]["packet"]))
            qbytes=bytes.fromhex(z["quotes_hex"]); carrier=z["provider"]
            c=[struct.unpack_from(">H",qbytes,i)[0] for i in range(1,len(qbytes),2)]
            n=len(p["utc"])
            keys=[f"{i}:{j}" for i in range(n) for j in range(i,n)]
            assert c==[len(bytes.fromhex(carrier[s]["packet"])) for s in keys]
            rows[k][label]={}
            for arm in ARMS:
                zz=z["arms"][arm]; inv=zz["quotes_delivered"]
                assert inv==(t0+len(qbytes)<=CAP)
                debt=t0+len(qbytes)*inv;coverage=set()
                codes=[f"{i}:{j}" for i,j in zz["plan"]]
                assert codes==[x[0] for x in zz["acquisition"]]
                for c0,left,amount,right,buy,miss in zz["acquisition"]:
                    pocket=carrier[c0]; fee=len(bytes.fromhex(pocket["packet"]))
                    assert fee==amount and debt==left and buy==(debt+fee<=CAP)
                    assert miss==(label=="partial" and c0==codes[-1])
                    if buy:
                        debt+=fee
                        if not miss and pocket["epoch"]==RELEASE:
                            beg,end=pocket["bounds"];coverage.update(t for t in first if beg<=t<end)
                    assert debt==right
                assert debt==zz["charged"]<=CAP
                out=expand(zz["result"]["answer"])
                allowed=first<=coverage
                unauthorized=out is not None and not allowed
                wrong=out is not None and out!=expected
                if arm!="skip-checks":
                    assert not wrong and not unauthorized
                    assert (out is not None)==allowed
                q=dict(exact=int(out==expected and allowed),old_retained=1,wrong=int(wrong),
                    unauthorized=int(unauthorized),refused=int(out is None),bytes=debt,
                    nomination=int(p["disagreement"]),budget_denial=sum(not x[4] for x in zz["acquisition"]))
                rows[k][label][arm]=q;total[arm].update(q)
    return dict(per=rows,totals=total,truth_lengths=sizes)
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(wire(run(json.load(f))).decode())
