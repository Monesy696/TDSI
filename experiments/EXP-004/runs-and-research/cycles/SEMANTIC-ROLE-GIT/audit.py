"""Independent raw record and frozen-artifact recomputation, no runner import."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def mask(x):
    return digest(["ROLE-GIT-OPAQUE-20261130-v1",x])[:24]

def main(gitdir,p):
    result=json.loads(Path(p).read_bytes())
    log = subprocess.check_output(["git","--no-replace-objects",f"--git-dir={gitdir}","log",
                                   "--format=%H %P",result["source_commit"]],text=True,timeout=10)
    graph={}
    for line in log.splitlines():
        key,*parents=line.split()
        graph[mask(key)]=tuple(map(mask,parents))
    assert len(graph)==result["graph_nodes"] and sum(map(len,graph.values()))==result["edges"]
    def grow(start):
        done=set()
        edge={start}
        while edge:
            done |= edge
            edge={p for k in edge for p in graph[k]}-done
        return done
    refs={}
    for root in result["exam_roots"]:
        first={root}
        p=root
        while graph[p]:
            p=graph[p][0]
            assert p not in first
            first.add(p)
        l,r=graph[root]
        refs[root,"first-parent-chain"]=(first,0)
        refs[root,"merged-side-exclusive"]=(grow(r)-grow(l),r)
    out={}
    for key, arm in result["arms"].items():
        binding=arm["trace"][-1][0]["bindings"]
        assert digest(binding)==arm["artifact_sha"]
        assert len(json.dumps(binding,sort_keys=True,separators=(",",":")).encode())==arm["artifact_bytes"]
        assert arm["spent"]==sum(event["op"]=="probe" for event,_ in arm["trace"])
        flip=int(key.split(":")[0])
        selector = (0 if binding[0]["first"]==("B7","F2")[flip] else 1) if binding else None
        audit=Counter()
        for row in arm["calls"]:
            root,family=row["root"],row["family"]
            target=refs[root,family][0]
            assert digest(sorted(target))==row["expected_sha"] and len(target)==row["expected_size"]
            if selector is None:
                state="refuse"
                alternative=None
            elif family=="first-parent-chain":
                alternative=set()
                cur=root
                while cur is not None:
                    assert cur not in alternative
                    alternative.add(cur)
                    parents=graph[cur]
                    cur=parents[selector if len(parents)==2 else 0] if parents else None
            else:
                ps=graph[root]
                alternative=grow(ps[1-selector])-grow(ps[selector])
            if alternative is not None:
                assert digest(sorted(alternative))==row["actual_sha"] and len(alternative)==row["actual_size"]
                state="exact" if alternative==target else "wrong"
            else:
                assert row["actual_sha"] is None and row["actual_size"] is None
            assert row["outcome"]==state and row["wrong_version_refused"]
            audit[state]+=1
        assert dict(audit)==arm["outcome"]
        out[key]=dict(audit)
    print(json.dumps({"arms":out,"unique_roots":len(result["exam_roots"]),
          "expected_hashes_recomputed":len(refs),"terminal_realizations_audited":sum(sum(x.values()) for x in out.values())},
          indent=2,sort_keys=True))
if __name__=="__main__":
    main(*sys.argv[1:])
