"""Sealed task construction uses graph structure, never selects fixtures from terminal oracle answers."""
import base64
import gzip
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
META=json.loads((HERE/"D2-SOURCE-CHECK.json").read_text())
ROOT=META["commit"]
HASH=META["source_graph_sha256"]
def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))
def sha(x):
    return hashlib.sha256(x).hexdigest()
def raw_input():
    p=HERE/"d2-input"
    raw=gzip.decompress(base64.b64decode(b"".join(z.read_bytes() for z in sorted(p.glob("*.part*")))))
    assert sha(raw)==HASH
    return raw
def load():
    graph={z[0]:z[1:] for z in map(str.split,raw_input().decode().splitlines())}
    assert len(graph)==2375 and all(p in graph for ps in graph.values() for p in ps)
    split=[[k for k in sorted(graph) if int(sha((META["split_salt"]+k).encode())[:8],16)%3==i] for i in range(3)]
    assert sha(enc(split).encode())==META["manifest_sha256"]
    return graph,split
def rank(xs,salt):
    return sorted(xs,key=lambda x:sha(enc([salt,x]).encode()))
def pairs(graph,cohort,salt):
    rows=rank([k for k in cohort if len(graph[k])==2],salt)[:3]
    assert len(rows)==3
    return [(h,p) for h in rows for v in graph[h] for p in (v,)]
def build(world,graph,cohort):
    scope_anchors=rank([k for k in cohort if len(graph[k])==2],"D2:terminal-anchor")[:2]
    anchor=scope_anchors[int(sha(world.encode())[:2],16)%2]
    a,b=graph[anchor]
    old=rank(pairs(graph,cohort,"D2:old"),"D2:old-pairs")
    cases=[]
    for j,(x,y) in enumerate(old):
        cases.extend([[f"old:{j}:f","ancestry",[x,y]],[f"old:{j}:r","ancestry",[y,x]]])
    targets=[a,b]+rank([k for k in cohort if k not in {a,b}],"D2:membership:"+world)[:6]
    signed=[(anchor,a),(a,anchor),(anchor,b),(b,anchor),(a,b),(b,a)]+old[:2]
    delegates=rank(cohort,"D2:degree:"+world)[:8]
    two_merge=rank([k for k in cohort if len(graph[k])==2],"D2:parent:"+world)[:4]
    query={
      1:("sides",[(a,b,t) for t in targets]),
      2:("signed",signed),
      4:("directional-edge",[(m,p) for m in two_merge for p in graph[m]]),
      8:("parent-degree",[(t,) for t in delegates]),
      16:("parent-position",[(m,p) for m in reversed(two_merge) for p in reversed(graph[m])])
    }
    for m,(name,examples) in query.items():
        cases += [[f"new:{m}:{j}",name,[m,m in (1,2),*v]] for j,v in enumerate(examples)]
    return cases
