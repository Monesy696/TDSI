from fractions import Fraction
import json
from pathlib import Path
import sys
import time

def emit(x):
    print(json.dumps(x,sort_keys=True,separators=(",",":")),flush=True)
def buy(k):
    emit(dict(op="buy",key=k))
    return json.loads(sys.stdin.readline())
def main():
    t=time.process_time()
    i=json.loads(sys.stdin.readline())
    if i["stage"]==1:
        q=Fraction(*i["model_q"])
        # Public task cardinalities only, not true outcomes. Both may wait/pay.
        if i["policy"]=="ordinary":
            # Terminal Bellman values: conditional later B is optional at no alternative late gain.
            value={"A":q*max(2,0)+(1-q)*0,"I":1,"wait":0}
            a=max(value,key=value.get)
        elif i["policy"]=="candidate":
            value={"A":q*2/Fraction(2),"I":1,"wait":0}
            a=max(value,key=lambda k:(value[k],q*2 if k=="A" else value[k]))
        else:
            a="I"
        r=buy(a)
        assert r["status"]=="ok"
        state=dict(dependency=i["parent"],version=i["version"],bought=a,receipt=r["receipt"],value=r["records"][0])
        emit(dict(op="submit",state=state,cpu=time.process_time()-t))
    else:
        p=Path("/snapshot.json")
        s=json.loads(p.read_text())
        qualified={"x":None,"y":None,"i":None}
        events=[]
        if s["bought"]=="I":
            qualified["i"]=s["value"]
        else:
            events.append("restore-paid-receipt")
            if s["dependency"] != i["parent"] or s["version"] != i["version"]:
                events.append("invalidated")
            elif "B" in i["menu"]:
                r=buy("B")
                if r["status"]=="ok":
                    qualified["x"],qualified["y"]=[u^v for u,v in zip(s["value"],r["records"][0])]
                    events.append("awakened")
            else:
                events.append("unavailable")
        emit(dict(op="submit",answer=qualified,events=events,cpu=time.process_time()-t))
if __name__=="__main__":
    main()
