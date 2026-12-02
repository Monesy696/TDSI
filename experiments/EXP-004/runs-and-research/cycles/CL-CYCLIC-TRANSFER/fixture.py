"""Freeze authored partial visibility, distinct from downstream learning."""
import hashlib
import itertools
import json
from pathlib import Path

def corpus(nodes, edges):
    forward={n:{n} for n in nodes}
    for a,b in edges:
        forward[a].add(b)
    for k in nodes:
        for n in nodes:
            if k in forward[n]: forward[n].update(forward[k])
    return {(a,b) for a,b in itertools.permutations(nodes,2)
            if b in forward[a] and a in forward[b]}

def digest(o):
    return hashlib.sha256("\0".join(o).encode()).hexdigest()

def fixture(record):
    ns=record["nodes"]
    actual=set(map(tuple,record["edges"]))
    all_possible=set(itertools.permutations(ns,2))
    current=corpus(ns,actual)
    # Deliberate topology stress: one real edge with largest marginal disruption,
    # with hash tie break. A second real edge is hash-first, regardless of effect.
    actual_order=lambda e:(len(corpus(ns,actual-{e})),digest(e))
    miss=min(actual,key=actual_order)
    second=min(actual-{miss},key=digest)
    known=actual-{miss,second}
    may=all_possible-actual
    # Include a false optional edge that would merge as many groups as possible
    # and one hypothesis-neutral hash-first edge.
    high=lambda e:(-len(corpus(ns,known|{e})),digest(e))
    decoy=min(may,key=high)
    other=min(may-{decoy},key=digest)
    uncertain={miss,second,decoy,other}
    lb=corpus(ns,known); ub=corpus(ns,known|uncertain)
    assert lb<=current<=ub and 0<len(lb)<len(ub)<len(all_possible)
    return dict(nodes=ns,stated=sorted(known),optional=sorted(uncertain),real=sorted(actual),
                counts=dict(necessary=len(lb),unresolved=len(ub-lb),
                            impossible=len(all_possible-ub),real_mutual=len(current)))

def main():
    here=Path(__file__).resolve().parent
    a=json.loads((here/"data/projection.json").read_text())["packages"]
    result={n:fixture(r) for n,r in a.items()}
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__": main()
