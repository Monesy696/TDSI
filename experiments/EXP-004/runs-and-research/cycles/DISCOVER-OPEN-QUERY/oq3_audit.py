"""Independent recomputation from frozen source and recorded experiment output."""
import hashlib
import json
from pathlib import Path
import sys

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def obscure(kind,x):
    return h("OQ-GATE-v1:"+kind+":"+x)[:24]

def part(a):
    return int(h("OQ-EVAL-NONCOUNTRY-v1:"+a)[:8],16)%3

def main(path,result):
    raw=json.loads(Path(path).read_bytes())
    measured=json.loads(Path(result).read_bytes())
    inv={obscure("entity",a):a for values in raw["entities"].values() for a in values}
    rel={obscure("relation",a):a for a in raw["tables"]}
    def evaluate(expr,a):
        left,right=expr
        m={e[1-left[1]] for e in raw["tables"][left[0]] if e[left[1]]==a}
        return {e[1-right[1]] for e in raw["tables"][right[0]] if e[1-right[1]]!=a and e[right[1]] in m}
    planned={
        "sea-upstream-river":("sea",(("river-to-sea",1),("river-to-river",1))),
        "sea-upstream-lake":("sea",(("river-to-sea",1),("lake-to-river",1))),
        "lake-through-river-sea":("lake",(("river-through-lake",1),("river-to-sea",0))),
        "lake-inflow-river-sea":("lake",(("river-to-lake",1),("river-to-sea",0))),
    }
    out={}
    for arm,m in measured["arms"].items():
        meter=0
        per=[0,0]
        for e in m["ledger"]:
            meter+=e["charge"]
            per[e["stage"]]+=e["charge"]
            assert meter==e["cumulative"]
        assert meter==m["spent"] and per==m["stage_spend"] and max(per)<=18 and meter<=36
        assert len({tuple(r["ask"]) for r in m["receipts"]})==meter
        nonempty=0
        for r in m["receipts"]:
            port,dir,root=r["ask"]
            assert part(inv[root])==1
            golden=sorted(obscure("entity",row[1-dir]) for row in raw["tables"][rel[port]]
                          if row[dir]==inv[root] and part(row[1-dir])!=2)
            assert golden==r["neighbors"]
            nonempty+=bool(golden)
        contracts={}
        for k,s in m["terminal"].items():
            kind,target=planned[k]
            held=[a for a in raw["entities"][kind] if part(a)==2]
            gold={a:evaluate(target,a) for a in held}
            positives=sum(bool(v) for v in gold.values())
            assert len(held)==s["terminal_roots"] and positives==s["positive_roots"]
            passed=False
            for art in s["artifacts"]:
                expr=[(rel[code],o) for code,o in art["expr"]]
                actual={a:evaluate(expr,a) for a in held}
                fpos=sum(len(actual[a]-gold[a]) for a in held)
                fneg=sum(len(gold[a]-actual[a]) for a in held)
                incorrect=sum(actual[a]!=gold[a] for a in held)
                assert (fpos,fneg,incorrect)==(art["false_positive_pairs"],art["false_negative_pairs"],art["error_roots"])
                passed |= incorrect==0 and positives>=3
            assert passed==s["passed"]
            contracts[k]=dict(positive_roots=positives, passed=passed)
        assert sum(s["passed"] for s in contracts.values())==m["formed"]
        out[arm]=dict(spend=meter,stage_spend=per,nonempty=nonempty, contracts=contracts)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
