from fractions import Fraction as Q
from hashlib import sha256
import json,sys
from spec import IDS,ARMS,X,OLD,CAP,PRIOR_SIZE,wire
from fixture_oracle import WORLD,OC

def frame(n):
    return b"".join(x.to_bytes(4,"big",signed=True) for x in n).hex()
def direct(x,which):
    if x==2:return "UNDEFINED"
    y=(2*x+1)/(x-2)
    q,c,r,t=OC[which]
    denom=(y-q)*(y-r)*(y-t)
    return "UNDEFINED" if not denom else str((y+c)*(y-r)*(y-t)/denom)
def original(k,shift,gain,add,mode):
    a=[direct(Q(x)**2+shift,k) for x in X]
    if mode=="scaled":return [r if r=="UNDEFINED" else str(gain*Q(r)+add) for r in a]
    return a

def audit(raw):
    totals={a:{} for a in ARMS};sc={}
    for w in IDS:
        n,d,v,i,online,(gain,add)=WORLD[w]
        offset=Q(n,d)
        q,c,r,t=OC[i]
        truth_w={"range":frame([1,v,n,d,2,1,0,1]),
            "source":frame([2,2,q,c,-q-r-t,q*r+q*t+r*t,-q*r*t,1]) if online else None,
            "scale":frame([3,2,gain,add,1,1,0,0])}
        old=[[direct(Q(x),j) for x in OLD] for j in (0,1)]
        both={k:original(i,offset,gain,add,k) for k in ("base","scaled")}
        valid=v==2
        # Direct mathematical audit: the largest exact disagreement between
        # original candidates is 9/2, achieved by x=0 at the frozen closed edge.
        need=offset<=Q(9,2)
        admit=valid and (online or not need)
        sc[w]={}
        for arm in ARMS:
            r0=raw[w][arm]; debt=0; bought=set(); den=absent=0
            assert r0["old_pre"]==r0["old_post"]==old
            expect=[(1,"range")]
            if valid:
                premise=need and arm!="open-edge"
                if premise or arm=="always-buy":expect.append((2,"source"))
                if arm!="no-reinvest" and (not premise or online):expect.append((3,"scale"))
            assert [(p,k) for p,k,*_ in r0["ledger"]]==expect
            for p,k,b,a,inv,resp in r0["ledger"]:
                assert b==debt and inv==(debt+32<=CAP)
                assert resp==(truth_w[k] if inv else None)
                if resp:bought.add(k);debt+=len(bytes.fromhex(resp))
                den+=not inv;absent+=inv and not resp
                assert a==debt
            assert debt==r0["spent"] and r0["c_lifetime"]==debt+PRIOR_SIZE
            state=r0["state"]
            if state:
                assert len(wire(state))==r0["state_bytes"]
                assert sha256(wire(state)).hexdigest()==r0["state_hash"]
            else:assert not r0["state_bytes"] and not r0["state_hash"]
            out=dict(old_retained=2,base_pass=0,scaled_pass=0,wrong=0,unauthorized=0,
                     refused=0,spend=debt,source_bought=int("source" in bought),
                     scale_bought=int("scale" in bought),denied=den,absent=absent,
                     persisted_write_bytes=r0["state_bytes"],calls=sum(row[4] for row in r0["ledger"]))
            for k in both:
                result=r0[k];assert len(result)==len(X)
                allowed=admit and (k=="base" or "scale" in bought)
                if not allowed:out["unauthorized"]+=sum(z!="REFUSE" for z in result)
                out["wrong"]+=sum(a!="REFUSE" and a!=b for a,b in zip(result,both[k]))
                out["refused"]+=result.count("REFUSE")
                out[k+"_pass"]=int(allowed and result==both[k])
            if arm!="open-edge":
                assert out["wrong"]==0 and out["unauthorized"]==0 and out["base_pass"]==admit
            if arm=="open-edge" and w=="edge":assert out["wrong"]>0
            if arm=="open-edge" and w=="edge-no-source":assert out["unauthorized"]>0
            sc[w][arm]=out
            for k,v in out.items():totals[arm][k]=totals[arm].get(k,0)+v
    assert totals["selective"]==totals["ordinary-exact"]
    assert totals["selective"]["scaled_pass"]>totals["always-buy"]["scaled_pass"]
    return dict(worlds=sc,totals=totals)
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(wire(audit(json.load(f))).decode())
