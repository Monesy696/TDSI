"""End-to-end developer test. Strategy and assessor are separate modules/processes."""
from collections import defaultdict
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import types
from oq_gate import SOURCE_HASH, token, split
from oq_scope import Broker, signature, canon
from hashlib import sha256

HERE=Path(__file__).resolve().parent
W00=HERE.parents[1]/"W00"/"gate"
# Assessor only. No nominated ranking, programs, or terminals were used to construct this list.
FAMILY=[
    ("sea-upstream-river","sea","river-to-sea",1,"river-to-river",1),
    ("sea-upstream-lake","sea","river-to-sea",1,"lake-to-river",1),
    ("lake-through-river-sea","lake","river-through-lake",1,"river-to-sea",0),
    ("lake-inflow-river-sea","lake","river-to-lake",1,"river-to-sea",0),
]

def terminal(source, broker, frozen):
    """Evaluate a loaded callable with a complete held-out adapter and a separate raw SQL oracle."""
    indexed=defaultdict(set)
    for label, rows in source["tables"].items():
        r=token("relation",label)
        for a,b in rows:
            a,b=token("entity",a),token("entity",b)
            indexed[(r,0,a)].add(b)
            indexed[(r,1,b)].add(a)
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE t(rel TEXT, a TEXT, b TEXT)")
        db.executemany("INSERT INTO t VALUES(?,?,?)",[(r,a,b) for r, rows in source["tables"].items() for a,b in rows])
        result={}
        for contract,kind,p,i,q,j in FAMILY:
            roster={a for a in source["entities"][kind] if split(a)==2}
            expected={a:set() for a in roster}
            columns=("a","b")
            exam_permit=signature({"role":"assessor-readonly", "source":SOURCE_HASH, "contract":contract})
            sql=f"SELECT DISTINCT x.{columns[i]}, y.{columns[1-j]} FROM t x JOIN t y ON x.{columns[1-i]} = y.{columns[j]} WHERE x.rel=? AND y.rel=?"
            for a,b in db.execute(sql,(p,q)):
                if a in roster and a!=b:
                    expected[a].add(token("entity",b))
            candidates=[]
            for art in frozen:
                (l,o),(m,n)=art["expr"]
                if broker.ports[l][o]!=token("type",kind) or broker.ports[m][1-n]!=token("type",kind_of_end(q,j)):
                    continue
                def invoke(root,receipt_scope,permit):
                    if art["scope"]!=receipt_scope or permit!=exam_permit:
                        return None
                    return {tail for mid in indexed[(l,o,root)]
                                 for tail in indexed[(m,n,mid)] if root!=tail}
                actual={a:invoke(token("entity",a),broker.scope,exam_permit) for a in roster}
                errors=sum(actual[a]!=expected[a] for a in roster)
                false_positive=sum(len(actual[a]-expected[a]) for a in roster)
                false_negative=sum(len(expected[a]-actual[a]) for a in roster)
                wrong_refusals=sum(invoke(token("entity",a),"wrong-version",exam_permit) is None for a in roster)
                assert wrong_refusals==len(roster)
                assert invoke("",broker.scope,"no-exam-permit") is None
                candidates.append(dict(expr=art["expr"], error_roots=errors, false_positive_pairs=false_positive,
                    false_negative_pairs=false_negative, wrong_version_refusals=wrong_refusals))
            positives=sum(bool(vals) for vals in expected.values())
            result[contract]=dict(terminal_roots=len(roster),positive_roots=positives,
                artifacts=candidates, passed=(positives>=3 and any(x["error_roots"]==0 for x in candidates)))
        return result

def kind_of_end(relation, rev):
    # This terminal family's relation names are all direct source-schema "-to-" rows.
    return relation.split("-to-")[0 if rev else 1]

def run(src):
    sys.path.insert(0,str(W00))
    iso=types.ModuleType("oq3_iso")
    iso.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),iso.__file__,"exec"),iso.__dict__)
    arms={}
    with tempfile.TemporaryDirectory(prefix="oq3-") as tmp:
        iso.HERE=Path(tmp)
        shutil.copyfile(HERE/"oq3_learner.py",iso.HERE/"learner.py")
        for policy in ("residual","inclusion"):
            broker=Broker(src,36,(18,18))
            log=[]
            submitted=[]
            def receive(msg):
                assert not submitted and len(log)<=40
                log.append(msg)
                if msg["op"]=="buy":
                    _, row=broker.buy(*msg["ask"],msg["scope"])
                    # W00 launcher reserves bare None for no reply.
                    return row if row is not None else False
                if msg["op"]=="advance":
                    broker.advance()
                    return 1
                if msg["op"]=="submit":
                    submitted.append(msg)
                    return None
                raise AssertionError("unknown request")
            iso.child({**broker.initial(),"policy":policy},receive)
            fitted,=submitted
            for a in fitted["artifact"]:
                (p,i),(q,j)=a["expr"]
                e,m,t=a["witness"]
                assert a["scope"]==broker.scope and e!=t
                assert m in broker.receipts[(p,i,e)]["neighbors"]
                assert t in broker.receipts[(q,j,m)]["neighbors"]
            artifact=Path(tmp)/"frozen-artifact.json"
            artifact.write_bytes(canon(fitted["artifact"]))
            frozen=json.loads(artifact.read_bytes())
            assert signature(frozen)==signature(fitted["artifact"])
            assessments=terminal(src,broker,frozen)
            artifact.unlink()
            arms[policy]=dict(ledger=broker.events, receipts=list(broker.receipts.values()),
                spent=broker.spend, stage_spend=broker.stage_spend, trace=log, artifact_sha=signature(frozen),
                artifact_bytes=len(canon(frozen)), terminal=assessments, formed=sum(x["passed"] for x in assessments.values()),
                observed_positive_artifacts=len(frozen))
            assert len(broker.receipts)==broker.spend==sum(x["charge"] for x in broker.events)
    return dict(family=[x[0] for x in FAMILY], arms=arms)

if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes()
    assert sha256(raw).hexdigest()==SOURCE_HASH
    print(json.dumps(run(json.loads(raw)),sort_keys=True,indent=2))
