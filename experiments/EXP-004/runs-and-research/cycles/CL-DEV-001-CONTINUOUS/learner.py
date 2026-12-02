import hashlib
import itertools
import json
import sys

IPC={}


def query(k):
    print(json.dumps({"ask":k},separators=(",",":")),flush=True)
    return json.loads(sys.stdin.readline())


class Count:
    def __init__(self,remaining):
        self.remaining=remaining
        self.ops={}
    def pay(self,k,n=1):
        assert 0<=n<=self.remaining
        self.remaining-=n
        self.ops[k]=self.ops.get(k,0)+n


def executable(s,x,c):
    c.pay("lower_call")
    if s.get("materialized") is not None:
        c.pay("ordinary_index_read")
        return s["materialized"][x]
    a,b=s["form"]
    left=[q if not a else p for k,p,q in s["rows"] if k==0 and (p if not a else q)==x]
    right=[q if not b else p for k,p,q in s["rows"] if k==1 and (p if not b else q) in left]
    c.pay("primitive_row_scan",2*len(s["rows"]))
    assert len(right)==1
    return right[0]-20


def candidates(kind):
    if kind=="map":
        return {tuple(a^b if op==0 else (a+b)%8 for a in range(8))
                for op in range(2) for b in range(8)}
    assert kind=="mask"
    return {tuple(int(bool(a&(1<<bit)))^inv for a in range(8)) for bit in range(3) for inv in (0,1)}


def refresh(a,s,c):
    arm=s["arm"]
    public=a["descriptor"]
    targeted=(arm!="full" and public["complete"] and 2+len(public["ids"])<8)
    required=public["ids"] if targeted else list(range(8))
    old=a["epoch"]-1
    assert s["epoch"]==old
    if targeted:
        cert=query(["proof"])
        c.pay("proof_check",2)
        assert (cert["old"],cert["new"],cert["complete"],cert["ids"])==(old,a["epoch"],True,required)
    idx={r[1]:r for r in s["rows"] if r[0]==1}
    for x in required:
        change=query(["verify",x])
        assert change["version"]==a["epoch"] and change["row"][:2]==[1,10+x]
        idx[10+x][:]=change["row"]
        c.pay("lower_update")
    if arm=="ordinary":
        # Conventional incremental materialization: update only verified keys.
        if s["materialized"] is None:
            forwards={x:y for k,x,y in s["rows"] if k==0}
            s["materialized"]=[idx[forwards[x]][2]-20 for x in range(8)]
            c.pay("ordinary_index_build",16)
        else:
            for x in required:
                s["materialized"][x]=idx[10+x][2]-20
                c.pay("ordinary_index_update")
    s["epoch"]=a["epoch"]
    remaining=12 if arm=="save-only" else 20-(len(required)+(2 if targeted else 0))
    for _ in range(remaining):
        j=len(s["evidence"])
        g,u=divmod(j,8)
        if g==len(a["contracts"]):
            break
        family,dependent=a["contracts"][g]
        x=(g+u+a["epoch"])%2
        p=executable(s,x,c) if dependent else x
        off=(u-p)%8
        reply=query(["probe",g,x,off])
        assert reply["code"]==u
        s["evidence"].append([g,u,reply["value"]])
        c.pay("observation_record")
    by={}
    for g,u,y in s["evidence"]:
        by.setdefault(g,{})[u]=y
    checked=[]
    for g,o in sorted(by.items()):
        if len(o)!=8 or str(g) in s["operators"] or g in s["rejected"]:
            continue
        family,dependent=a["contracts"][g]
        pool=candidates(family)
        c.pay("candidate_values_built", (16 if family=="map" else 6)*8)
        trials=[]
        for t in sorted(pool):
            c.pay("candidate_tests")
            if all(t[i]==o[i] for i in range(8)):
                trials.append(t)
        if len(trials)==1:
            s["operators"][str(g)]={"table":trials[0],"kind":family,"dependent":dependent,
                                     "basis":[] if not dependent else [s["lineage"]],
                                     "observed":8,"formed":a["epoch"]}
            c.pay("formation")
        else:
            s["rejected"].append(g)
            c.pay("revoke_candidate")
        checked.append([g,len(trials)])
    assert query(["over-limit"])=={"denied":"budget"}
    return dict(state=s,targeted=targeted,checked=checked)


def apply(a,s,c):
    assert a["epoch"]==s["epoch"]
    core=[]
    for x,y in a["routine"]:
        core.append(executable(s,x,c)==y)
        c.pay("core_contract")
    pred=[]
    for g,x,off in a["goals"]:
        opt=s["operators"].get(str(g))
        c.pay("offer")
        if opt is None:
            pred.append(None)
        else:
            p=executable(s,x,c) if opt["dependent"] else x
            pred.append(opt["table"][(p+off)%8])
            c.pay("upper_execution")
    return dict(core=core,pred=pred)


def main():
    a=json.loads(sys.stdin.readline())
    raw=open("/snapshot.json","rb").read()
    assert hashlib.sha256(raw).hexdigest()==a["sha"]
    s=json.loads(raw)
    c=Count(a["remaining"])
    r=(apply if a["phase"]=="apply" else refresh)(a,s,c)
    r.update(ops=c.ops,read_bytes=len(raw))
    print(json.dumps(r,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
