import errno
import hashlib
import itertools
import json
import sys


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def request(obj):
    print(json.dumps(obj,sort_keys=True,separators=(",",":")),flush=True)
    return json.loads(sys.stdin.readline())


def cost(kind,detail):
    if not request(dict(op="cost",kind=kind,detail=detail))["ok"]:
        raise StopIteration(kind)


def access(path):
    try:
        with open(path,"rb") as f:
            f.read(1)
        return "unexpected"
    except OSError as e:
        return errno.errorcode.get(e.errno,"other")


def member(edges,form,x,y):
    a,b=form
    left={v if not a else u for typ,u,v in edges if typ==0 and (u if not a else v)==x}
    right={u if not b else v for typ,u,v in edges if typ==1 and (v if not b else u)==y}
    return bool(left&right)


def fit(a,s):
    missing=access(a["canary"])
    assert missing=="ENOENT"
    lessons=[]
    for x,y in a["training"]:
        r=request(dict(op="teacher",pair=[x,y]))
        if "denied" in r:
            raise StopIteration("teacher")
        lessons.append([x,y,r["member"]])
    traces=[]
    for a1,b1 in itertools.product((0,1),repeat=2):
        form=[a1,b1]
        cost("search",form)
        evidence=[]
        for x,y,label in lessons:
            cost("estimate",[form,x,y])
            pred=member(s["edges"],form,x,y)
            cost("validate",[form,x,y])
            evidence.append([x,y,pred,label])
        traces.append(dict(form=form,evidence=evidence,fit=all(v==label for _,_,v,label in evidence)))
    winners=[t["form"] for t in traces if t["fit"]]
    if len(winners)!=1:
        return dict(candidate=None,traces=traces,probe=missing)
    cost("form",winners[0])
    return dict(candidate=winners[0],traces=traces,probe=missing)


def apply(a,s):
    denied=request(dict(op="feedback",request="correctness"))=={"denied":"terminal-feedback"}
    blocked=access(a["canary"])
    assert denied and blocked=="ENOENT"
    spent=[]
    for x,y in a["goals"]:
        try:
            cost("execute",[x,y])
        except StopIteration:
            return dict(status="budget",partial=spent,offsite=blocked,feedback="denied")
        spent.append(member(s["edges"],s["ability"]["form"],x,y))
    return dict(status="issued",values=spent,offsite=blocked,feedback="denied")


def main():
    a=json.loads(sys.stdin.readline())
    b=open("/snapshot.json","rb").read()
    assert digest(b)==a["sha"]
    s=json.loads(b)
    try:
        result=(fit if a["stage"]=="fit" else apply)(a,s)
    except StopIteration as e:
        result=dict(status="budget",stop=str(e))
    result["read_bytes"]=len(b)
    print(json.dumps(result,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
