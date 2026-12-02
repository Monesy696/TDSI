import hashlib
import json
import sys


def op(fn,x,y,k):
    return x^y^k if fn=="xor" else (x+y+k)%8


def revise(q,a):
    assert q["epoch"]==0 and a["epoch"]==1
    assert a["affected_x"]==0 and len(a["equivalence"])==8
    q["epoch"]=1
    keep=[]
    if q["arm"]=="semantic":
        keep=[y for y,tuple_result in enumerate(a["equivalence"]) if tuple_result[0] is True]
    elif q["arm"]=="ordinary":
        keep=list(filter(lambda y:a["equivalence"][y][0],range(8)))
    q["keep_low"]=keep
    q["affected_x"]=a["affected_x"]
    return dict(state=q,examined=8 if q["arm"] in ("semantic","ordinary") else 0)


def repair(q,a):
    assert q["epoch"]==1 and a["epoch"]==2
    samples=a["new_lower"]
    assert [y for y,_ in samples]==list(range(8))
    q["epoch"]=2
    q["patch"]=None if q["arm"]=="stale" else [v for _,v in samples]
    return dict(state=q,fitted_rows=0 if q["patch"] is None else len(samples))


def apply(q,a):
    ans=[]; lower_calls=0
    for scope,v,kind,x,y,z in a["requests"]:
        if scope!=q["scope"] or v!=q["epoch"]:
            ans.append("denied");continue
        if kind=="independent":
            ans.append((y+z)%8);continue
        hit=q["epoch"]>0 and x==q["affected_x"]
        if q["epoch"]==1 and hit and q["arm"]!="stale":
            if kind=="full" or y not in q["keep_low"]:
                ans.append(None);continue
        f,_,_,_,k=q["lower"]
        lower_calls+=1
        u=q["patch"][y] if hit and q["patch"] is not None else op(f,x,y,k)
        _,g,j=q["upper"]
        v1=op(g,u,z,j)
        ans.append(v1 if kind=="full" else v1&1)
    return dict(answers=ans,lower_calls=lower_calls)


def main():
    a=json.loads(sys.stdin.readline())
    with open("/snapshot.json","rb") as f:
        raw=f.read()
    assert hashlib.sha256(raw).hexdigest()==a["sha"]
    q=json.loads(raw)
    func={"certify":revise,"repair":repair,"apply":apply}[a["phase"]]
    out=func(q,a); out["read_bytes"]=len(raw)
    print(json.dumps(out,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
