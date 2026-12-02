from collections import Counter
import itertools
import json
from pathlib import Path
import sys

def rank(rows):
    span={0}
    for v in rows:
        span|={x^v for x in span}
    return len(span).bit_length()-1

def audit(data):
    totals={}
    pairs=[]
    for w in data["worlds"]:
        totals_w={}
        decode=dict((x//8,z) for x,z in w["source"])
        assert [decode[i] for i in range(16)]==w["mapping"]==w["source_worker"]["out"]
        y=lambda x: (decode[x//8]&w["weight"]).bit_count()&1
        for case,c in w["targets"].items():
            m,fees=c["menu"],c["fees"]
            def price(q):
                return sum(m[i][2] for i in q)+sum(fees[x] for x in {m[i][0] for i in q})
            quota=c["budget"]
            for arm,t in c["trials"].items():
                co=totals_w.setdefault(arm,Counter())
                ids=t["take"]["out"]
                assert t["take"]["spend"]==price(ids)<=quota and len(ids)==len(set(ids))
                ev=t["take"]["events"]
                sampled=[i[0]["i"] for i in ev if i[0]["op"]=="sample"]
                assert ids==sampled
                assert [i[1]["y"] for i in ev if i[0]["op"]=="sample"]==[y(m[i][1]) for i in ids]
                assert t["stream"]==[[m[i][1],y(m[i][1])] for i in ids]
                rs=rank([decode[m[i][1]//8] for i in ids])
                if arm=="exact":
                    feasible=(q for j in range(1,5) for q in itertools.combinations(range(len(m)),j) if price(q)<=quota)
                    best=min((-rank([decode[m[i][1]//8] for i in q]),price(q),len(q),q) for q in feasible)
                    assert tuple(ids)==best[-1]
                co[case+"_rank"]+=rs
                co["probes"]+=len(ids);co["query"]+=price(ids)
                for key,r in t["cross"].items():
                    proc=r["fit"]["out"]
                    assert proc["hypotheses"]==2**(4-rs)
                    held=set(range(16))-{x//8 for x,b in t["stream"]}
                    if proc["prediction"] is None:
                        expect={"opportunities":len(held),"state":"refused","wrong":0}
                    else:
                        bad=sum(proc["prediction"][x]!=y(x*8) for x in held)
                        expect={"opportunities":len(held),"state":"wrong" if bad else "valid","wrong":bad}
                    assert r["verdict"]==expect
                    co[case+"_"+key+"_"+expect["state"]]+=1
                    assert r["work"]==sum(e["charged"] for e in r["ledger"])
                    if key=="fit_retain":
                        co["proxy_with_retained_fit"]+=r["work"]+t["work_through_query"]
                assert t["work_through_query"]==sum(e["charged"] for e in t["ledger"])
        pairs.append({"seed":w["seed"],"metrics":totals_w})
        for k,v in totals_w.items():
            totals.setdefault(k,Counter()).update(v)
    return {"totals":totals,"pairs":pairs}

if __name__=="__main__":
    a,b=(json.loads(Path(p).read_text()) for p in sys.argv[1:])
    del a["physical"];del b["physical"]
    assert a==b
    print(json.dumps(audit(a),indent=2,sort_keys=True))
