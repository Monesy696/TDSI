"""Versioned use of an archived called capability in a different executable contract."""
from collections import Counter
import base64
import bisect
from functools import lru_cache
from hashlib import sha256
import json
import lzma
from pathlib import Path
import subprocess
import sys

from run import PIN, SYMBOLS, digest, execute, mask

NEW="7fff56f5172c48b6f3aedf17ee14ef5c2533dfd1"
EXPECTED_OLD="cc69437ff806989a5fb9dda535cd2a36393a18d8e3c749a834490e7dcb7e3271"
HERE=Path(__file__).resolve().parent

def get_old():
    data=lzma.decompress(base64.b64decode((HERE/"srg01"/"primary.json.xz.b64").read_bytes()))
    assert sha256(data).hexdigest()==EXPECTED_OLD
    old=json.loads(data)
    assert old["source_commit"]==PIN
    row=old["arms"]["0:scoped-binding"]
    fitted,=row["trace"][-1][0]["bindings"]
    assert digest([fitted])==row["artifact_sha"] and row["outcome"]=={"exact":40}
    return fitted,row["artifact_sha"]

def run(git_path):
    def g(*args):
        return subprocess.check_output(["git","--no-replace-objects",f"--git-dir={git_path}",*args],text=True,timeout=6)
    assert g("rev-parse","3.1.0^{commit}","3.1.1^{commit}").split()==[PIN,NEW]
    assert g("rev-parse","--is-shallow-repository").strip()=="false"
    data={s[0]:tuple(s[1:]) for s in map(str.split,g("rev-list","--topo-order","--parents",NEW).splitlines())}
    ids={raw:mask(raw) for raw in data}
    rank={i:k for k,i in enumerate(ids.values())}
    old_ids=set(g("rev-list",PIN).splitlines())
    added=set(data)-old_ids
    assert len(added)==34 and len(data)==5409
    assert len(set(ids.values()))==len(ids)
    assert all(rank[ids[y]]>rank[ids[x]] for x,ps in data.items() for y in ps)
    legal=min((x for x in added if len(data[x])==2),key=lambda x:digest(["SRG02-calibration",x]))
    questions=sorted(added-{legal},key=lambda x:digest(["SRG02-heldout",x]))
    prior, prior_digest=get_old()
    regimes=("stable","flipped")
    outcomes={}
    # Training/binding and all numerical execution happen before native labels.
    for regime in regimes:
        roles=SYMBOLS if regime=="stable" else SYMBOLS[::-1]
        graph={ids[x]:{r:ids[p] for r,p in zip(roles if len(ps)==2 else ("single",), ps)} for x,ps in data.items()}
        ver=digest([NEW,"SRG02",regime,digest(graph)])
        manifest={"allowed_from":prior["scope"] if regime=="stable" else None,
                  "new_scope":ver,"source_policy":"stable-alias" if regime=="stable" else "schema-rotation"}
        for arm in ("reuse","ordinary-version-aware","relearn","call-cut","revocation-control"):
            log=[]; work=Counter()
            can_carry=manifest["allowed_from"]==prior["scope"]
            if arm=="revocation-control":
                # Retain the exact old record, no permission or repair allowed.
                bound=dict(prior)
            elif can_carry and arm!="relearn":
                bound=dict(prior,scope=ver)
                log.append(dict(action="authorized-scope-migration", old_artifact=prior_digest, charge=0))
            else:
                header=g("cat-file","commit",legal).split("\n\n",1)[0].splitlines()
                pair=[ids[s[7:]] for s in header if s.startswith("parent ")]
                assert len(pair)==2
                symbol,=sorted(k for k,v in graph[ids[legal]].items() if v==pair[0])
                log.append(dict(action="header-role", root=ids[legal], symbol=symbol, charge=1))
                bound=dict(first=symbol,scope=ver,witness=digest(log[-1]))
            def need_chain(root):
                if bound["scope"]!=ver:
                    return None
                if arm=="ordinary-version-aware":
                    seq=[]
                    while root is not None:
                        seq.append(root)
                        gs=graph[root]
                        root=gs.get("single",gs.get(bound["first"]))
                    work["ordinary_chain_calls"]+=1
                    work["chain_nodes"]+=len(seq)
                    return tuple(reversed(seq))
                # Invoke the immutable SRG01 implementation rather than rebuild it.
                work["actual_old_callable_calls"]+=1
                trusted_nodes=execute(bound,ver,graph,root,"first-parent-chain")
                if trusted_nodes is None:
                    return None
                work["chain_nodes"]+=len(trusted_nodes)
                return tuple(sorted(trusted_nodes,key=rank.__getitem__,reverse=True))
            @lru_cache(maxsize=2)
            def chain(tip):
                return need_chain(tip)
            def ancestor(tgt,root):
                work["ancestry_tests"]+=1
                stack=[root]
                visited=set()
                while stack:
                    y=stack.pop()
                    if y==tgt:
                        return True
                    if y in visited or rank[y]>rank[tgt]:
                        continue
                    visited.add(y)
                    work["edge_rows_walked"]+=len(graph[y])
                    stack.extend(graph[y].values())
                return False
            def intro(tip,target):
                if arm=="call-cut":
                    return "REFUSED"
                bases=chain(tip)
                if bases is None:
                    return "REFUSED"
                j=bisect.bisect_left(range(len(bases)),True,key=lambda i:ancestor(target,bases[i]))
                return bases[j] if j<len(bases) else None
            old={ids[x]:chain(ids[x]) for x in (NEW,PIN)}
            fresh=[(ids[tip], ids[x], intro(ids[tip],ids[x])) for tip in (NEW,PIN) for x in questions]
            outcomes[regime+":"+arm]={"record":log,"bound_sha":digest(bound),"calls":dict(work),
                "latest_relation_bytes":len(json.dumps(bound,sort_keys=True,separators=(",",":")).encode()),
                "old":{t:digest(seq) if seq is not None else None for t,seq in old.items()},
                "new":fresh, "cost":sum(r["charge"] for r in log)}
    expected_old={}
    expected={}
    for tip in (NEW,PIN):
        order=g("rev-list","--first-parent",tip).splitlines()[::-1]
        expected_old[ids[tip]]=digest([ids[x] for x in order])
        for target in questions:
            eligible=set(g("rev-list","--ancestry-path",tip,"^"+target).splitlines())
            # The strict range excludes target, so re-admit self exactly when on this chain.
            eligible.add(target)
            first=next((ids[x] for x in order if x in eligible),None)
            expected[ids[tip],ids[target]]=first
    for arm,v in outcomes.items():
        v["old_exact"]=sum(expected_old[t]==h for t,h in v["old"].items())
        score=Counter("refused" if y=="REFUSED" else "exact" if y==expected[t,x] else "error" for t,x,y in v["new"])
        v["score"]=dict(score)
    return dict(base=PIN,updated=NEW,archived_artifact=prior_digest,purchased_legal_root=ids[legal],
                expected_old=expected_old,expected=[(t,x,y) for (t,x),y in expected.items()],
                distinct_merge_introductions=sum(y is not None and y!=x for (_,x),y in expected.items()),
                outcomes=outcomes)

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
