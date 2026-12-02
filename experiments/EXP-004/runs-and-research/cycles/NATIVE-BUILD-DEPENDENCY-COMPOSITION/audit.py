from hashlib import sha256
from math import isqrt
import json,sys,zlib
from spec import PHASE,POINTS,ARMS,wire

def oracle(n):
    t=str(5**n-1); h=2166136261
    for b in t.encode():h=((h^b)*16777619)&0xffffffff
    p=h%997+1
    while p<2 or any(p%i==0 for i in range(2,isqrt(p)+1)):p+=1
    return f"{t} {p}\n"
def check(r):
    exp="41 "+str(zlib.crc32(b"world"))+" 10507\n"
    assert r["old_pre"]["out"]==r["old_post"]["out"]==exp
    score={}
    for name,v in r["phases"].items():
        assert v["forms"]["stack"]==r["phases"]["initial"]["forms"]["stack"]
        assert v["forms"]["coeff"]==r["phases"]["initial"]["forms"]["coeff"]
        assert v["forms"]["transport"]["pc_hash"]
        c=dict(plan=v["arms"]["scoped-dag"]["flags"],metadata=v["forms"])
        assert v["state_bytes"]==len(wire(c)) and v["state_sha"]==sha256(wire(c)).hexdigest()
        assert set(v["arms"])==set(ARMS)
        score[name]={}
        for a,x in v["arms"].items():
            exact=sum(e["status"]==0 and e["out"]==oracle(p) for e,p in zip(x.get("exe",[]),POINTS))
            status=x["state"]; unauthorized=name=="wrong-version" and status=="ran"
            if a in ("ordinary-pkgconf","scoped-dag"):
                assert (status=="refused" and exact==0) if name=="wrong-version" else (status=="ran" and exact==len(POINTS))
            if name!="wrong-version" and a=="public-only":assert status=="link-failed"
            if name=="switched" and a=="root-only-stale":assert status=="link-failed"
            if name=="wrong-version" and a=="root-only-stale":assert unauthorized and exact==len(POINTS)
            score[name][a]=dict(exact=exact,unauthorized=unauthorized,state=status)
    assert r["phases"]["initial"]["forms"]["transport"]!=r["phases"]["switched"]["forms"]["transport"]
    return dict(old_phase_outputs=exp,phases=score,score_rule="Exact C exit plus independent Python big-int, FNV and primality; unauthorized counted separately.")
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(wire(check(json.load(f))).decode())
