"""Log-only preregistered check, independent of controller and learner."""
import json
import sys

def audit(data):
    assert data["before"]==data["after"]
    rows={(r["mode"],r["id"]):r for r in data["rows"]}
    scores={(r["mode"],r["id"]):r for r in data["verdicts"]}
    assert len(rows)==len(scores)==20
    modes=("named-first","inline-first","inline-late","flat","guard")
    ids=("Q7","Q2","Q4","Q9")
    assert all(rows[m,"Q7"]["packet"]==rows[m,"Q2"]["packet"] for m in modes)
    assert all(rows[m,"Q7"]["submitted"]==rows[m,"Q2"]["submitted"] for m in modes)
    ref={"Q7":[2,3,4,0,1],"Q2":[2]*5,"Q4":[2,3,4,0,1],"Q9":[2]*5}
    res={}
    for mode in modes:
        costs=data["accounts"][mode]
        verdicts=[]
        total=costs["acquisition"]
        for k in ids:
            row=rows[mode,k]
            assert row["meter"]==sum(e.get("charged",0) for e in row["events"])
            total+=row["meter"]
            assert row["cumulative"]==total<=costs["cap"]
            s=row["submitted"]
            if s is None:
                result=None
                points=0
            else:
                p=s["program"]
                arr=list(range(5))
                for op in p:
                    arr=[2]*5 if op=="C" else [(x+1)%5 if op=="I" else (x*2)%5 for x in arr]
                result=arr==ref[k]
                points=next((i+1 for i,(x,y) in enumerate(zip(arr,ref[k])) if x!=y),5)
            assert result is scores[mode,k]["correct"]
            assert points==scores[mode,k]["external_points"]
            verdicts.append(result)
        assert total==costs["learner_total"]
        res[mode]={"codes":verdicts,"correct":verdicts.count(True),"wrong":verdicts.count(False),
                   "refused_or_capped":verdicts.count(None),"learner_total":total,
                   "final_points":sum(scores[mode,k]["external_points"] for k in ids)}
    for k in ids:
        a,b=rows["named-first",k],rows["inline-first",k]
        assert a["meter"]==b["meter"] and a["submitted"]["program"]==b["submitted"]["program"]
    assert res["named-first"]["codes"]==res["inline-first"]["codes"]==[True,False,True,True]
    assert res["inline-late"]["codes"]==res["flat"]["codes"]==[False,True,True,True]
    assert res["guard"]["codes"]==[None,None,True,True]
    return res

if __name__=="__main__":
    a,b=[json.load(open(p)) for p in sys.argv[1:]]
    out=audit(a)
    assert audit(b)==out
    del a["physical"], b["physical"]
    assert a==b
    print(json.dumps({"logical_replay_equal":True,"arms":out},indent=2))
