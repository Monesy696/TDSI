"""Cross-cycle archival arithmetic only. Never imports the learner or experiment oracle."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re

CYCLES=Path(__file__).resolve().parents[2]/"cycles"
NAMES=("CL-DEV-001-CONTINUOUS","CL-CERTIFICATE-ECONOMICS","CL-GIT-PROVENANCE",
       "CL-CYCLIC-TRANSFER","CL-DISCOVER-ACTION","CL-FLIGHT-SCHEMA","CL-IDENTITY-BOUNDARY")

def read(name,run):
    p=CYCLES/name/"results"
    m=dict((f,h) for h,f in re.findall(r"(?m)^([0-9a-f]{64})\s+([a-z]+\.json)$",(p/"run-status.txt").read_text()))
    source=p/(run+".json.gz.b64")
    encoded=source.read_bytes() if source.exists() else b"".join(f.read_bytes() for f in sorted(p.glob(run+".b64.*")))
    raw=gzip.decompress(base64.b64decode(encoded))
    digest=hashlib.sha256(raw).hexdigest()
    assert m[run+".json"]==digest
    assert m["audit.json"]==hashlib.sha256((p/"audit.json").read_bytes()).hexdigest()
    return digest,json.loads(raw)

def marks(vals,refs):
    assert len(vals)==len(refs)
    return dict(n=len(refs),exact=sum(a==b for a,b in zip(vals,refs)),
                false=sum(a not in (None,"refuse") and a!=b for a,b in zip(vals,refs)),
                withheld=sum(a in (None,"refuse") and a!=b for a,b in zip(vals,refs)))

def extract(data):
    a,e,g,y,d,f,i=data
    # A01: arithmetic sensitivity uses the support tape, not a rerun with added fees.
    initial=a["worlds"]["sparse"]
    tape=initial["arms"]["candidate"]["epochs"][-1]["state"]["evidence"]
    reserve=initial["arms"]["save-only"]["epochs"][-1]["state"]["evidence"]
    assert reserve==tape[:len(reserve)]
    needed=max(n for n,r in enumerate(tape,1) if r[0]==3)
    continuous=dict(letters=len(tape),reserve=len(reserve),extra_contract_prefix=needed,
                    additional_fee_headroom=len(tape)-needed,
                    authority_sparse_positions=initial["authority_row_checks"])
    for cand in ("candidate","ordinary","full","save-only"):
        z=initial["arms"][cand]["epochs"][-1]
        continuous[cand]=dict(contracts=len(z["state"]["operators"]),logical=z["op_cumulative"])
    # E01: no conversion from VM callbacks into A01's legal receipt credits.
    econ={}
    for label,es in e["data"].items():
        out={}
        for arm,r in es.items():
            l={x["label"]:x["vm"] for x in r["ledger"]}
            pub=(l["publish:1"]-l["cold"])+(l["publish:2"]-l["consume:1:1"])
            own=r["usage"]["vm"]-l["cold"]-pub
            assert own>=0
            out[arm]=dict(cold=l["cold"],publisher=pub,replicas=own,total=r["usage"]["vm"],wire=r["usage"]["wire"])
        econ[label]=out
    # G01: isolate last new pair block, not extra independent sources.
    n=len(g["graphs"][2])*2
    git={}
    for arm,r in g["records"].items():
        app=[a["result"] for a in r["trace"] if a["phase"]=="apply"][2]
        git[arm]=dict(**marks(app["high"][-n:],g["gold"][2]["up"][-n:]),purchases=len(r["payments"]))
    cyclic={}
    for arm,r in y["result"].items():
        o={}
        for family in ("email","importlib"):
            z=r["apps"][family]["result"]["pred"]
            _,trits,actual,_=y["truth"][family]
            o[family]=dict(**marks(z,trits),confidence_on_unknown=sum(v in ("+","-") and t=="?" for v,t in zip(z,trits)),
              factual_false=sum(v in ("+","-") and (v=="+")!=t for v,t in zip(z,actual)))
        cyclic[arm]=o
    decision={}
    for fam,r in d["data"].items():
        j={}
        for arm,z in r["policies"].items():
            q=z["branches"]; applied=[x["action"] for x in q if x["action"]["status"]=="applied"]
            j[arm]=dict(applied=len(applied),value=sum(x["actual"]["difference"] for x in applied),
                paid=sum(len(x["paid"]) for x in q),safety_losses=sum(not x["actual"]["preserved"] for x in applied))
        decision[fam]=j
    flights={}
    scores=f["references"]["11"]
    for arm,r in f["arms"].items():
        z,tail=r["month"]["11"]["app"]["result"]
        flights[arm]=dict(fork=marks(z["forks"]["u:v"],scores["compound"]),paid=r["paid"],
                          index_rows=tail["work"]["index_rows"])
    flights["stale_fold"]=marks(f["stale"]["result"][0]["joined"]["u"][-6:],scores["scores"]["u"][-6:])
    identity={}
    for menu,worlds in i["results"].items():
        r={}
        for arm in worlds["0"]:
            count={"identity_errors":0,"compound_errors":0,"identity_withheld":0,"compound_withheld":0,"paid":0}
            for world,records in worlds.items():
                target=i["truth"][world]
                a=marks(records[arm]["out"]["direct"],[v for w,v in target["refs"]])
                b=marks(records[arm]["out"]["fork"],target["fork"])
                count["identity_errors"]+=a["false"];count["compound_errors"]+=b["false"]
                count["identity_withheld"]+=a["withheld"];count["compound_withheld"]+=b["withheld"]
                count["paid"]+=len(records[arm]["receipts"])
            r[arm]=count
        identity[menu]=r
    return dict(continuous=continuous,journal=econ,git=git,cyclic=cyclic,actions=decision,flight=flights,identity=identity)

def main():
    norms=[]
    hashes={}
    for direction in ("primary","replay"):
        batch=[read(n,direction) for n in NAMES]
        hashes[direction]=dict(zip(NAMES,[h for h,_ in batch]))
        norms.append(extract([x for _,x in batch]))
    assert norms[0]==norms[1], "review discrepancy"
    print(json.dumps(dict(logical_equal=True,source_sha=hashes,findings=norms[0]),indent=2,sort_keys=True))

if __name__=="__main__": main()
