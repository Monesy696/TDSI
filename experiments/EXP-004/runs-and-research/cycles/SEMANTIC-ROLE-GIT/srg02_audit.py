"""Feedforward dataflow recomputation from raw graph; no binary search or runner import."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def tok(x):
    return digest(["ROLE-GIT-OPAQUE-20261130-v1",x])[:24]

def main(repo,input_file):
    res=json.loads(Path(input_file).read_bytes())
    rows=subprocess.check_output(["git","--no-replace-objects",f"--git-dir={repo}",
        "log","--topo-order","--format=%H %P",res["updated"]],text=True,timeout=8).splitlines()
    assert len(rows)==5409
    DAG={}
    reachable={}
    targets={t for _,t,_ in res["expected"]}
    for row in reversed(rows):
        node,*p=map(tok,row.split())
        prior=tuple(p)
        DAG[node]=prior
        here={node} & targets
        for parent in prior:
            here |= reachable[parent]
        reachable[node]=here
    gold={}
    for tip in (tok(res["base"]),tok(res["updated"])):
        chain=[]
        w=tip
        while w is not None:
            chain.append(w)
            w=DAG[w][0] if DAG[w] else None
        chain.reverse()
        assert digest(chain)==res["expected_old"][tip]
        gold[tip]={x:None for x in targets}
        placed=set()
        for curr in chain:
            for hit in reachable[curr]-placed:
                gold[tip][hit]=curr
            placed |= reachable[curr]
    assert all(y==gold[t][x] for t,x,y in res["expected"])
    assert len({(t,x) for t,x,_ in res["expected"]})==66
    assert sum(y is not None and y!=x for _,x,y in res["expected"])==res["distinct_merge_introductions"]
    summary={}
    for arm,data in res["outcomes"].items():
        assert data["cost"]==sum(x["charge"] for x in data["record"])<=1
        score=Counter("refused" if y=="REFUSED" else "exact" if y==gold[t][x] else "error" for t,x,y in data["new"])
        assert dict(score)==data["score"]
        old_n=sum(h==res["expected_old"][t] for t,h in data["old"].items())
        assert old_n==data["old_exact"]
        summary[arm]={"new":score,"old_exact":old_n,"credits":data["cost"]}
    print(json.dumps(dict(recomputed_source_nodes=len(DAG),audited_terminal_pairs=66,
                recorded_realizations=66*len(summary),summary=summary),sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
