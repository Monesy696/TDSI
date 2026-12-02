"""Reconstruct selected construct metrics from raw logs, independently of JS."""
import json
import sys

x=json.load(open(sys.argv[1]))["observations"]
v=lambda k:x[k]["value"]
n=v("s4-nested-overlap")
assert sum(len(i) for i in n["both"]["references"])==12
assert len(bytes.fromhex(n["natural"]["data"]["hex"]))==8
assert n["natural"]["data"]["bitLength"]==64
e=v("s4-empty-natural-selection")
assert len(e["natural"]["dict"])==0 and e["forced"]["data"]["bitLength"]==40
a=v("s4-actual-source-and-equivalent-slot")
delta=v("s4-signed-all-opportunity")["delta"]
r={k:sum(row[k] for row in delta["delta"]) for k in ("dCost","dSuccess","dWrong")}
assert r["dCost"]+delta["dAcquisition"]==delta["allCost"]==a["base"]["spent"]-a["macro"]["spent"]
assert a["equivalent"]["spent"]==a["macro"]["spent"]
assert r["dSuccess"]==delta["dSuccess"] and r["dWrong"]==delta["dWrong"]
r["passed_controls"]=sum(z["ok"] for z in x.values())
r["base_total"]=a["base"]["spent"]
r["macro_total"]=a["macro"]["spent"]
r["development_cost_difference"]=delta["dAcquisition"]
r["all_cost_difference"]=delta["allCost"]
print(json.dumps(r,indent=2))
