"""Recalculate from raw files without importing the preflight driver or evaluator."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from math import prod
import argparse
import json

def parse(path):
    return [json.loads(l) for l in path.read_text().splitlines()]

def compute(root):
    env=json.loads((root/"environment.json").read_text())
    for name,digest in env["outputs"].items():
        assert sha256((root/name).read_bytes()).hexdigest() == digest
    src={(r["cell"],r["mode"]):r for r in parse(root/"source.jsonl")}
    rs=[r for p in sorted(root.glob("raw-*.jsonl")) for r in parse(p)]
    paired=defaultdict(dict)
    arms=defaultdict(Counter)
    for r in rs:
        k=(r["cell"],r["mode"])
        assert r["arm"] not in paired[k]
        paired[k][r["arm"]]=r
        a=arms[r["arm"]]
        s=src[k]
        assert s["snap"]==r["snap"]
        assert r["source_cost"] == sum(map(len,s["episodes"].values()))
        source={name:"".join(str(int(z==y)) for x,z,y in hist)
                for name,hist in s["episodes"].items()}
        assert source == r["source"]
        def rank(weighted):
            f=2 if weighted else 1
            def x(name):
                b=source[name]
                good=b.count("1"); bad=b.count("0")
                return Fraction(good+2,good+4+bad*f),name
            return min(r["eligible"],key=x)
        assert r["ranks"] == [rank(False),rank(True)]
        if r["arm"]!="ADAPT":
            assert r["review"]==rank(r["arm"][0]=="W")
        obs=Counter(); reserved=Counter()
        for label,(phase,cost,pool) in r["tx"].items():
            obs[phase]+=cost
            if pool: reserved[phase]+=cost
            assert pool == label.startswith("buy/")
            if pool: assert cost==r["offered"][label[4:]][0]
        assert [obs[i] for i in range(3)]==r["obs"]
        assert [reserved[i] for i in range(3)]==r["reserve"]
        assert all(reserved[i]<=3 and obs[i]-reserved[i]<=27 for i in range(3))
        assert sum(obs.values())<=90
        assert all(len(bits)==sum(key.startswith(name+"/") for key in r["tx"])
                   for name,bits in r["checked"].items())
        assert set(r["selected"])<=set(r["legal"])<=set(r["offered"])
        assert set(r["selected"])==set(r["outcomes"])
        assert not set(r["tx"]) & set(r["rejected"])
        for name in r["selected"]:
            bits=r["checked"][name]
            assert (bits.count("1") >=17) == (r["outcomes"][name]=="verified")
        if r["mode"] in ("missing","stale"):
            assert not r["legal"] and not r["selected"]
        if r["mode"]=="duplicate":
            assert r["work"]["duplicate_receipts"]==2 and len(r["selected"])==1
        truth=[[sum(
            term*j for term,j in [(x,prod(m[0] for m in parts))]+[
                (b,prod(a for a,_ in parts[i+1:])) for i,(_,b) in enumerate(parts)])
            %101 for x in r["terminal_inputs"]] for parts in r["terminal_reference"]]
        if "learning_inputs" in r:
            for name in ("A","B","V","P","X"):
                learning=[x for x,_,_ in s["episodes"].get(name,[])]+r["learning_inputs"].get(name,[])
                assert len(learning)==len(set(learning))
                assert not (set(learning)&set(r["terminal_inputs"]))
        actual=[[["reject" if y is None else "pass" if y==t else "error"
                  for y,t in zip(outputs,target,strict=True)]
                 for outputs,target in zip(snapshot,truth,strict=True)] for snapshot in r["answers"]]
        assert actual == r["terminal"]
        passed=[{i for i,row in enumerate(phase) if set(row)=={"pass"}} for phase in actual]
        a.update(r["work"])
        a.update(dict(runs=1,stage0=obs[0],stage1=obs[1],stage2=obs[2],
                      obs=sum(obs.values()),source_obs=r["source_cost"],reserve=sum(reserved.values()),
                      legal=len(r["legal"]),signal=len(r["signal"]),purchases=len(r["selected"]),
                      successes=list(r["outcomes"].values()).count("verified"),
                      path_failures=list(r["outcomes"].values()).count("validation_failed"),
                      new=len(passed[1]-passed[0]),lost=len(passed[0]-passed[1]),
                      kept=len(passed[0]&passed[1]),old=len(passed[0]),
                      failed_ledger=len(r["rejected"]),wall_ns=r["perf"][0],cpu_ns=r["perf"][1]))
        a.update("end_"+v for row in actual[-1] for v in row)
        a["max_bytes"]=max(a["max_bytes"],r["bytes"])
        a["max_python_peak"]=max(a["max_python_peak"],r["perf"][2])
        r["net"]=len(passed[1])-len(passed[0])
    wires=defaultdict(Counter)
    for (cell,mode),z in paired.items():
        assert len(z)==5
        assert len({r["snap"] for r in z.values()})==1
        assert len({json.dumps(r["offered"],sort_keys=True) for r in z.values()})==1
        assert z["E0"]["review"]==z["E1"]["review"] and z["W0"]["review"]==z["W1"]["review"]
        assert z["E0"]["selected"]==z["E1"]["selected"] and z["W0"]["selected"]==z["W1"]["selected"]
        wires[cell].update(dict(slots=1,flips=int(z["E0"]["review"]!=z["W0"]["review"]),
                                candidate_ties=int(z["W1"]["net"]==z["ADAPT"]["net"]),
                                candidate_lower=int(z["W1"]["net"]<z["ADAPT"]["net"]),
                                candidate_higher=int(z["W1"]["net"]>z["ADAPT"]["net"])))
    return dict(arms=arms,paired=wires,source_unique=sum(len(x) for r in src.values() for x in r["episodes"].values()))

def stable(root):
    allrows=[]
    for p in sorted(root.glob("*.jsonl")):
        for r in parse(p):
            r.pop("perf",None)
            r.pop("source_cpu_ns",None)
            allrows.append(r)
    return allrows

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("raw",type=Path)
    ap.add_argument("--repeat",type=Path)
    args=ap.parse_args()
    result=compute(args.raw)
    if args.repeat:
        assert stable(args.raw)==stable(args.repeat)
        compute(args.repeat)
    print(json.dumps(result,sort_keys=True,indent=2))
