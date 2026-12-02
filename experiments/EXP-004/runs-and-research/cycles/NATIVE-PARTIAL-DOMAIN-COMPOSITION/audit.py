from fractions import Fraction as Q
from sys import argv
import json
from contract import IDS,ARMS,OLD,NEW,CAP,wire
from worlds import W,O,H

def frame(ns):
    return b"".join(n.to_bytes(4,"big",signed=True) for n in ns).hex()
def outer(z,v):
    q,c,r,s=z
    return frame([1,v,q,c,-(q+r+s),q*r+q*s+r*s,-q*r*s,1])
def inner(z,v):
    a,b,c,d=z
    return frame([2,v,a,b,c,d,a*d-b*c,1])
def original(z,g,xs):
    q,c,r,s=z;a,b,j,k=g
    ans=[]
    for x in map(Q,xs):
        if not j*x+k:ans.append("UNDEFINED");continue
        y=(a*x+b)/(j*x+k)
        den=(y-q)*(y-r)*(y-s)
        ans.append(str((y+c)*(y-r)*(y-s)/den) if den else "UNDEFINED")
    return ans
def check(raw):
    by={};tot={}
    for w in IDS:
        z,g,v=W[w];old=original(O,H,OLD)
        eligible=g is not None and v==2
        truth=original(z,g,NEW) if eligible else ["REFUSE"]*len(NEW)
        by[w]={}
        for arm in ARMS:
            rr=raw[w][arm];k=("old-outer","old-inner")
            order=[(0,t) for t in k]
            if arm=="full-review":order += [(1,t) for t in k]
            order.append((1,"new-inner"))
            if arm!="reuse-only":order += [(2,"new-outer"),(3,"new-inner")]
            log=rr["receipt_log"]
            assert [tuple(r[:2]) for r in log]==order
            responses={(p,"old-outer"):outer(O,1) for p in (0,1)}
            responses.update({(p,"old-inner"):inner(H,1) for p in (0,1)})
            responses[(2,"new-outer")]=outer(z,2)
            if g is not None:responses[(3,"new-inner")]=inner(g,v)
            debt=0;n=0;pn=0;missing=0;denied=0
            for p,k,l,h,inv,receipt in log:
                assert l==debt and inv==(debt+32<=CAP)
                actual=responses.get((p,k)) if inv else None
                assert receipt==actual
                if actual:
                    debt+=len(bytes.fromhex(actual))
                    if p>=2:n+=1
                denied+=not inv
                missing+=inv and actual is None
                pn+=inv
                assert h==debt
            assert debt==rr["spent"] and rr["process_calls"]==pn
            assert rr["old_before"]==rr["old_after"]==old
            seq=rr["new"]
            assert len(seq)==len(NEW)
            wrong=sum(a!=b and a!="REFUSE" for a,b in zip(seq,truth))
            correct=sum(a==b for a,b in zip(seq,truth))
            refused=seq.count("REFUSE")
            earned=int(eligible and correct==len(truth))
            wants=eligible and arm in ("reinvest","ordinary-exact","erase-domain")
            assert rr["epoch_ok"]==wants and bool(rr["new_node"])==wants
            if not wants:assert refused==len(NEW)
            if eligible and arm in ("reinvest","ordinary-exact"):assert earned and not wrong
            if eligible and arm=="erase-domain":assert wrong and not earned
            m=dict(retained=1,earned=earned,wrong=wrong,correct=correct,refused=refused,spent=debt,
              new_spent=n*32,new_receipts=n,process_calls=pn,unavailable=missing,denied=denied,
              stale_receipt=int(w=="old-bridge-version" and any(r[:2]==[3,"new-inner"] and r[-1] for r in log)),
              phase_state_write_bytes=sum(rr["state_io"]))
            by[w][arm]=m
            if arm not in tot:tot[arm]={x:0 for x in m}
            for x,y in m.items():tot[arm][x]+=y
    a,b=[raw[w]["reinvest"]["new_node"] for w in IDS[:2]]
    assert a["value"]==b["value"] and a["hole"]!=b["hole"]
    return dict(worlds=by,totals=tot)
if __name__=="__main__":
    with open(argv[1]) as f:print(wire(check(json.load(f))).decode())
