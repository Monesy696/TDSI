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

if __name__=="__main__":
    case=json.loads(input())
    print(json.dumps(nominate(case),sort_keys=True))
