import bisect
import hashlib
import itertools
import json
import sys


def transform(p,x):
    axes,offset=p
    return offset ^ sum(((x>>j)&1)<<i for i,j in enumerate(axes))


def learn(a):
    fits=[]
    for p in itertools.product(itertools.permutations(range(3)),range(8)):
        if all(transform(p,x)==y for x,y in a["examples"]):
            fits.append(p)
    return dict(program=fits[0] if len(fits)==1 else None,hypotheses=len(fits),tested=48)


def key(r):
    return r["type"]+":"+str(r["source_version"])


def archive(a):
    rows=a["rows"]
    arm=a["arm"]
    index=None
    if arm=="dependency":
        index={}
        for i,row in enumerate(rows):
            index.setdefault(key(row),[]).append(i)
    elif arm=="sorted":
        index=sorted((key(row),i) for i,row in enumerate(rows))
    return dict(node=dict(arm=arm,scope=a["scope"],rows=rows,index=index),
                touched=len(rows) if index is not None else 0)


def promote(q,a):
    e=a["certificate"]
    arm=q["arm"]
    selected=[]
    if e is not None:
        assert e["scope"]==q["scope"] and e["source_version"]==2
        tag=e["type"]+":2"
        if arm=="dependency":
            selected=q["index"].get(tag,[])
        elif arm=="sorted":
            z=q["index"]
            i=bisect.bisect_left(z,[tag,-1])
            j=bisect.bisect_right(z,[tag,len(q["rows"])])
            selected=[t[1] for t in z[i:j]]
        elif arm=="periodic":
            selected=range(min(6,len(q["rows"])))
    admitted=[]; checks=[]
    for i in selected:
        if len(checks)>=6:
            raise ValueError("inspection budget")
        row=q["rows"][i]
        f=row["type"]==e["type"]
        s=row["source_version"]==e["source_version"]
        checks.append([row["id"],f,s])
        if f and s:
            admitted.append(row)
    executable=dict(scope=q["scope"],epoch=1,certificate=e,active=admitted)
    return dict(node=executable,inspected=checks)


def apply(q,a):
    active={r["id"]:r for r in q["active"]}
    e=q["certificate"]
    outputs=[]
    for scope,epoch,item in a["calls"]:
        if scope!=q["scope"] or epoch!=q["epoch"]:
            outputs.append("denied")
        elif item not in active or e is None:
            outputs.append(None)
        else:
            row=active[item]
            outputs.append([row["id"],row["source_version"],transform(e["program"],row["code"])])
    return dict(outputs=outputs,calls=len(a["calls"]))


def main():
    a=json.loads(sys.stdin.readline())
    if a["phase"]=="learn":
        result=learn(a)
    elif a["phase"]=="archive":
        result=archive(a)
    else:
        with open("/snapshot.json","rb") as f:
            b=f.read()
        assert hashlib.sha256(b).hexdigest()==a["sha"]
        q=json.loads(b)
        result=promote(q,a) if a["phase"]=="promote" else apply(q,a)
        result["read_bytes"]=len(b)
    print(json.dumps(result,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
