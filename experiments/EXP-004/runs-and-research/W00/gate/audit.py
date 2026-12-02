"""Independent log-only reconstruction; does not import solver or evaluator."""
import copy
import json
import sys

def summarize(d):
    rows = {r["id"]: r for r in d["rows"]}
    assert len(rows) == len(d["rows"])
    assert rows["T1"]["trace"] == rows["T2"]["trace"]
    assert rows["T1"]["accepted"]["program"] == [1,4]
    assert rows["T2"]["accepted"]["program"] == [1,4]
    assert d["frozen_before"] == d["frozen_after"]
    assert sum(m["op"] == "submit" for m in rows["B2"]["trace"]) == 1
    assert rows["B3"]["outcome"] == "forbidden"
    for name, cap in [("primary_ledger",d["primary_cap"]),("low_ledger",d["low_cap"])]:
        balance = 0
        for e in d[name]:
            assert e["charged"] in (0,e["requested"])
            assert bool(e["charged"]) == e["allowed"]
            balance += e["charged"]
            assert balance == e["after"] <= cap
    assert rows["L2"]["outcome"] == "budget"
    outcomes = {}
    for r in rows.values():
        outcomes[r["outcome"]] = outcomes.get(r["outcome"],0)+1
    for row in d["external"]:
        a,b = rows[row["id"]]["submission"]
        ref = [0]*7 if row["id"] in ("B1","B2") else [4,5,6,0,1,2,3]
        assert ([((a*i+b)%7) for i in range(7)] == ref) is row["verdict"]
    return {"opportunities":len(rows), "outcomes":outcomes,
            "blind_verdicts":{r["id"]: r["verdict"] for r in d["external"]},
            "ledger_total":{k:sum(e["charged"] for e in d[k]) for k in ("primary_ledger","low_ledger")}}

def normalized(data):
    result = copy.deepcopy(data)
    result.pop("physical")
    for row in result["access"]:
        for k in list(row["access"]):
            if k.endswith("/hidden.txt") or k.endswith("/evaluator.py"):
                row["access"]["<"+k.rsplit("/",1)[-1]+">"] = row["access"].pop(k)
    return result

if __name__=="__main__":
    one,two = [json.load(open(p)) for p in sys.argv[1:]]
    a,b = summarize(one),summarize(two)
    assert a == b and normalized(one) == normalized(two)
    print(json.dumps({"logical_record_replay_equal":True,**a},indent=2,sort_keys=True))
