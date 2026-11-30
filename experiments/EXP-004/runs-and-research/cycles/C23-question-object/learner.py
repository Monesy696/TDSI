import hashlib
import json
import sys


def digest(o):
    return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def evaluate(s,r,p):
    i,a,j,b=r
    x,y=p
    return any(y in s["base"][j][b].get(str(h),[]) for h in s["base"][i][a].get(str(x),[])
               if h%5 in (1,2))


def ask(pair):
    print(json.dumps(dict(ask=pair),separators=(",",":")),flush=True)
    value=json.loads(sys.stdin.readline())
    assert type(value.get("member")) is bool
    return value["member"]


def main():
    a=json.loads(sys.stdin.readline())
    raw=open("/snapshot.json","rb").read()
    assert hashlib.sha256(raw).hexdigest()==a["sha"]
    s=json.loads(raw)
    phase=a["phase"]
    calls=0
    def v(r,p):
        nonlocal calls
        calls+=1
        return evaluate(s,r,p)
    if phase=="plan":
        menu=a["menu"]; h=s["live"]
        grid=[[v(r,p) for r in h] for p in menu]
        if s["arm"]=="object":
            pick=max(range(len(menu)),key=lambda j:sum(x!=y for i,x in enumerate(grid[j]) for y in grid[j][i+1:]))
        elif s["arm"]=="ordinary":
            pick=min(range(len(menu)),key=lambda j:max(grid[j].count(False),grid[j].count(True)))
        else:
            assert s["arm"]=="fixed"
            pick=0
        result=dict(question=dict(pair=menu[pick],predictions=grid[pick],phase=1,
                            prior=digest(h),authorization=digest(menu)),grid=grid)
    elif phase=="ask":
        q=s["question"]; p=q["pair"]
        assert q["phase"]==1 and q["prior"]==digest(s["live"])
        assert a["goal"]==digest(q) and p in a["menu"] and q["authorization"]==digest(a["menu"])
        assert q["predictions"]==[v(h,p) for h in s["live"]]
        label=ask(p)
        result=dict(label=label,survivors=[h for h,pred in zip(s["live"],q["predictions"],strict=True) if pred==label])
    elif phase=="check":
        pair=a["pair"]; answer=ask(pair)
        survivors=[h for h in s["live"] if v(h,pair)==answer]
        result=dict(label=answer,survivors=survivors,winner=survivors[0] if len(survivors)==1 else None)
    else:
        assert phase=="apply"
        result=dict(values=[v(s["winner"],p) if s["winner"] is not None else None for p in a["goals"]])
    result.update(evaluations=calls,read_bytes=len(raw))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
