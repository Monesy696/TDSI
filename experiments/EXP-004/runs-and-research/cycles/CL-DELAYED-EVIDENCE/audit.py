from fractions import Fraction
from itertools import product
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import sys

def information_calibration():
    vals={}
    worlds=list(product(range(2),repeat=5))
    for q in (Fraction(0),Fraction(3,4),Fraction(1)):
        policies={}
        for first in ("A","I"):
            score=Fraction()
            for late,p in ((False,1-q),(True,q)):
                groups=defaultdict(list)
                for x,y,m,n,i in worlds:
                    exposure=(m,n,x^m,y^n) if late and first=="A" else (m,n) if first=="A" else (i,)
                    groups[exposure].append((x,y,i))
                score+=p*sum(Fraction(len(g),len(worlds))*sum(len({z[j] for z in g})==1 for j in range(3)) for g in groups.values())
            policies[first]=score
        assert policies=={"A":q*2,"I":1}
        vals[str(q)]={k:str(v) for k,v in policies.items()}
    return vals

def audit(path):
    x=json.loads(Path(path).read_bytes())
    observed={}
    primary={"certain":[2,2,1],"credible":[1,2,1],"missing":[1,1,1],"wrong-version":[0,0,1]}
    for w,arms in x["worlds"].items():
        counts={}
        for arm,d in arms.items():
            ledger=[]
            for e,m in enumerate(d["stages"],1):
                for event in m[:-1]:
                    r=event["response"]
                    assert r["status"]=="ok"
                    b=json.dumps(r["records"],sort_keys=True,separators=(",",":")).encode()
                    ledger.append([r["receipt"],e,"learn",event["request"]["key"],1,len(b),hashlib.sha256(b).hexdigest()])
            assert ledger==d["ledger"] and len(ledger)<=2 and len(set(r[1] for r in ledger))==len(ledger)
            assert d["expired_read"]=={"status":"menu"}
            assert d["snapshot_bytes"] <= 1024
            end=d["stages"][1][-1]
            truth=x["terminal_truth"][w]
            answers=end["answer"]
            assert all(v is None or truth[k]==v for k,v in answers.items())
            counts[arm]=dict(correct=sum(v is not None for v in answers.values()),refused=sum(v is None for v in answers.values()),
                             bought=[r[3] for r in ledger],events=end["events"])
        assert [counts[k]["correct"] for k in ("candidate","ordinary","immediate")]==primary[w]
        observed[w]=counts
    return {"tiny_worlds_per_probability":32,"exact_values":information_calibration(),"metered_paths":observed}

if __name__=="__main__":
    raw,replay=map(audit,sys.argv[1:])
    assert raw==replay
    print(json.dumps(raw,sort_keys=True,indent=2))
