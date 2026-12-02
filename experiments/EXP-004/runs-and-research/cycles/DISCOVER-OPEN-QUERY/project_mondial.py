"""Deterministic evaluator-side projection, without learning or outcome labels."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

SOURCE_SHA="d44d3aca03c1ac4936691ed6442b68c60c96a0e75320c75e6be40f021fc34888"
TYPES=("river","lake","sea","island")
def enc(d):
    return json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(b):
    return hashlib.sha256(b).hexdigest()
def main():
    raw=Path(sys.argv[1]).read_bytes()
    assert len(raw)==4624560 and sha(raw)==SOURCE_SHA
    # stdlib ET does not resolve the external DTD; this pinned file is parsed as data only.
    r=ET.fromstring(raw)
    ends={f:[x.get("id") for x in r.findall(f)] for f in TYPES}
    kind={x:t for t,k in ends.items() for x in k}
    assert len(kind)==sum(map(len,ends.values()))
    tables={}
    malformed=[]
    def add(table,src,v,t):
        if kind.get(v)!=t:
            malformed.append([table,src,v,t,kind.get(v)])
            return
        tables.setdefault(table,set()).add((src,v))
    for t in ("river","lake"):
        for x in r.findall(t):
            for rel in x.findall("to"):
                k=rel.get("watertype")
                assert k in TYPES[:-1]
                add(t+"-to-"+k,x.get("id"),rel.get("water"),k)
            if t=="river":
                for rel in x.findall("through"):
                    add("river-through-lake",x.get("id"),rel.get("lake"),"lake")
    for x in r.findall("island"):
        for k in TYPES[:-1]:
            for v in x.get(k,"").split():
                add("island-in-"+k,x.get("id"),v,k)
    for x in r.findall("sea"):
        for v in x.get("bordering","").split():
            add("sea-bordering-recorded",x.get("id"),v,"sea")
    # Preserve original directed storage. Symmetric semantic view is for the later independent scorer.
    out={"upstream_sha":SOURCE_SHA,"entities":{a:sorted(q) for a,q in ends.items()},
         "tables":{k:[list(v) for v in sorted(rows)] for k,rows in tables.items()},
         "invalid_references":malformed}
    target=Path(sys.argv[2])
    target.write_bytes(enc(out)+b"\n")
    split={f:[0,0,0] for f in ends}
    for f,ids in ends.items():
        for y in ids:
            n=int(sha(("OQ-EVAL-NONCOUNTRY-v1:"+y).encode())[:8],16)%3
            split[f][n]+=1
    summary={"source_sha":SOURCE_SHA,"projection_sha":sha(target.read_bytes()),
             "entities":{k:len(v) for k,v in ends.items()},"rows":{k:len(v) for k,v in tables.items()},
             "invalid_reference_count":len(malformed),"subject_splits":split,
             "scored_labels":0,"learning_runs":0}
    print(json.dumps(summary,indent=2,sort_keys=True))
if __name__=="__main__":
    main()
