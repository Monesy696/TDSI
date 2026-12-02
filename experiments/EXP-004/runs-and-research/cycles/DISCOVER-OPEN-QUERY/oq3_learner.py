"""Generic finite two-leg relation nomination; deliberately no semantic registry."""
import json
import sys
from collections import defaultdict
from itertools import product

def nominate(case):
    by = defaultdict(list)
    scan = 0
    for rel, a, b in case["rows"]:
        by[(rel, 0)].append((a,b))
        by[(rel, 1)].append((b,a))
        scan += 2
    ports = { (rel, inverse): sig[::1-2*inverse]
              for rel,sig in case["ports"].items() for inverse in (0,1)}
    direct = defaultdict(set)
    for k,sig in ports.items():
        direct[tuple(sig)].update(by[k])
    out, looked, made = [], 0, 0
    for p,q in product(sorted(ports), repeat=2):
        if p[0] == q[0] or ports[p][1] != ports[q][0]:
            continue
        # A public policy restriction for OQ1: forward-first paths were inspected
        # in OQ0. Test proposals with a reverse leg first instead.
        if p[1] != 1:
            continue
        looked += 1
        idx = defaultdict(list)
        src = set()
        for a,b in by[q]:
            idx[a].append(b)
            src.add(a)
        mid = {b for _,b in by[p]}
        cycles, pairs = 0, set()
        for a,b in by[p]:
            for c in idx[b]:
                made += 1
                if a == c:
                    cycles += 1
                else:
                    pairs.add((a,c))
        if not pairs:
            continue
        endpoint = tuple((ports[p][0],ports[q][1]))
        gains = pairs - direct[endpoint]
        out.append(dict(expr=[p,q], ports=endpoint, distinct_pairs=len(pairs),
                        nontrivial_roots=len({a for a,_ in pairs}),
                        already_direct=len(pairs)-len(gains), novel_pairs=len(gains),
                        overlap=len(mid & src), incoming_distinct=len(mid),
                        cycles=cycles))
    # Both strategies get the same entire profiles, at the same logical cost.
    # Structural heuristic values nonredundancy; ordinary join inclusion policy
    # values estimated intermediate coverage followed by meaningful root support.
    if case["policy"] == "residual":
        rank = lambda z: (-z["novel_pairs"], -z["nontrivial_roots"], z["expr"])
    elif case["policy"] == "inclusion":
        from fractions import Fraction
        rank = lambda z: (-Fraction(z["overlap"],z["incoming_distinct"]),
                          -z["nontrivial_roots"],-z["distinct_pairs"],z["expr"])
    else:
        raise ValueError("policy")
    ranked = sorted(out,key=rank)
    return dict(op="submit", selected=ranked[:3], audit=out,
                work=dict(scan_rows=scan, eligible_programs=looked, materialized_matches=made))


def fit(case):
    from hashlib import sha256
    scope=case["scope"]
    roots={a:t for a,t in case["probe_roots"]}
    profiles=nominate(case)
    proposals=profiles["selected"]
    state=[{"roots_seen":set(),"witness":None} for _ in proposals]
    receipts={}
    attempts=0
    def buy(p,root):
        nonlocal attempts
        key=(*p,root)
        if key not in receipts:
            attempts += 1
            print(json.dumps(dict(op="buy",ask=key,scope=scope)),flush=True)
            row=json.loads(input())
            if row is False:
                return None
            assert row["scope"]==scope and tuple(row["ask"])==key
            receipts[key]=row["neighbors"]
        return receipts[key]
    for stage in range(2):
        if stage:
            print('{"op":"advance"}',flush=True)
            assert json.loads(input())==1
        for s,z in zip(state,proposals):
            if s["witness"] is not None:
                continue
            p,q=map(tuple,z["expr"])
            start=attempts
            candidates=sorted((a for a,t in roots.items() if t==z["ports"][0] and a not in s["roots_seen"]),
                key=lambda a:sha256(("OQ3-main-roots:"+a).encode()).digest())
            for a in candidates[:12]:
                if attempts-start>=6:
                    break
                s["roots_seen"].add(a)
                first=buy(p,a)
                for b in first or ():
                    if attempts-start>=6:
                        break
                    if b not in roots:
                        continue
                    second=buy(q,b)
                    for c in second or ():
                        if a!=c:
                            s["witness"]=[a,b,c]
                            break
                    if s["witness"]:
                        break
                if s["witness"]:
                    break
    print(json.dumps({"op":"submit","proposed":proposals,"work":profiles["work"],
        "artifact":[{"expr":z["expr"],"witness":s["witness"],"scope":scope}
                    for s,z in zip(state,proposals) if s["witness"] is not None]},sort_keys=True),flush=True)

if __name__=="__main__":
    fit(json.loads(input()))
