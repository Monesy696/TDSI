"""Assay real indexed row receipts and audit them with a raw table scan."""
import hashlib
import json
from pathlib import Path
import sys
from oq_gate import SOURCE_HASH, token, split
from oq_scope import Broker, verify_member

def main(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE_HASH
    source=json.loads(raw)
    broker=Broker(source,3,(2,2))
    view=broker.initial()
    assert all(broker.folds[a]==broker.folds[b]==0 for _,a,b in view["rows"])
    requests=[(r,rev,root) for root,typ in view["probe_roots"] for r,ports in sorted(view["ports"].items())
              for rev in (0,1) if ports[rev]==typ][:80]
    seen=set()
    taken=[]
    def ask(query,verdict,scope=None):
        e,r=broker.buy(*query,broker.scope if scope is None else scope)
        assert e["reason"]==verdict
        if r is not None:
            rel, rev, root=query
            table=next(p for p in source["tables"] if token("relation",p)==rel)
            expected=sorted(token("entity",edge[1-rev]) for edge in source["tables"][table]
                         if token("entity",edge[rev])==root and split(edge[1-rev])!=2)
            # Sorted exhaustive raw scan is independent of the broker's opaque index.
            assert r["neighbors"]==expected
            assert all(broker.folds[q]!=2 for q in expected)
            if verdict=="complete-in-scope":
                assert query not in seen
                seen.add(query)
            absent=min(broker.active-set(expected))
            assert verify_member(r,root,absent,broker.scope,query,broker.active)=="no-in-scope"
            assert verify_member(dict(r,complete_within_scope=False),root,absent,broker.scope,query,broker.active)=="unknown"
            assert verify_member(r,root,"out-of-scope",broker.scope,query,broker.active)=="unknown"
            assert verify_member(r,root,"not-observed","wrong",query,broker.active)=="unknown"
            assert verify_member(r,root,"not-observed",broker.scope,requests[79],broker.active)=="unknown"
            if expected:
                assert verify_member(r,root,expected[0],broker.scope,query,broker.active)=="yes-in-scope"
        taken.append((e,r))
        return r
    wrong,_=broker.buy(*requests[0],"wrong-scope")
    assert wrong["reason"]=="invalid" and wrong["charge"]==0
    ask(requests[0],"complete-in-scope")
    ask(requests[0],"replay")
    ask(requests[1],"complete-in-scope")
    ask(requests[2],"budget")
    broker.advance()
    ask(requests[2],"complete-in-scope")
    ask(requests[3],"budget")
    assert broker.spend==3 and broker.stage_spend==[2,1]
    assert sum(e["charge"] for e in broker.events)==3
    print(json.dumps(dict(dev_edges=len(view["rows"]),probe_roots=len(view["probe_roots"]),
                   stages=broker.stage_spend, events=broker.events, trace=taken,
                   learned_contracts=0, terminal_calls=0),sort_keys=True,indent=2))
if __name__=="__main__":
    main(sys.argv[1])
