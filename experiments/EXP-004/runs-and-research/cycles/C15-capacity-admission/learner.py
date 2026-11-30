import hashlib
import itertools
import json
import sys


def convert(p,x):
    axes,offset=p
    return offset ^ sum(((x>>j)&1)<<i for i,j in enumerate(axes))


def learn(a):
    eligible=[]
    for p in itertools.product(itertools.permutations(range(3)),range(8)):
        if all(convert(p,x)==y for x,y in a["examples"]):
            eligible.append(p)
    return dict(fit=eligible[0] if len(eligible)==1 else None,matching=len(eligible))


def admit(a):
    rows=a["rows"]
    assert [r["kind"] for r in rows]==["A","B"] and all(r["past_hits"]==0 for r in rows)
    m=a["method"]
    visits=0
    if m=="both":
        take=rows
    elif m in ("A","B","cue"):
        kind=a["cue"] if m=="cue" else m
        take=[next(r for r in rows if r["kind"]==kind)]
    elif m=="ordinary":
        # Utility is the probability the record becomes usable times one exact output.
        visits=2
        k=a["accuracy_quarters"]
        take=[max(rows,key=lambda r:k if r["kind"]==a["cue"] else 4-k)]
    else:
        raise ValueError(m)
    return dict(snapshot=dict(rows=take,epoch=0),utility_evaluations=visits)


def apply(a):
    with open("/snapshot.json","rb") as f:
        b=f.read()
    assert hashlib.sha256(b).hexdigest()==a["sha"]
    store=json.loads(b)
    assert store["epoch"]==0
    cert=a["certificate"]
    outcomes=[]
    for epoch,kind in a["calls"]:
        if epoch != 1:
            outcomes.append("denied")
        elif kind != cert["type"]:
            outcomes.append(None)
        else:
            known=next((r for r in store["rows"] if r["kind"]==kind),None)
            outcomes.append(None if known is None else
                            [kind,known["marker"],convert(cert["program"],known["code"])])
    return dict(outcomes=outcomes,read_bytes=len(b))


def main():
    a=json.loads(sys.stdin.readline())
    f={"fit":learn,"admit":admit,"apply":apply}[a["phase"]]
    print(json.dumps(f(a),sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
