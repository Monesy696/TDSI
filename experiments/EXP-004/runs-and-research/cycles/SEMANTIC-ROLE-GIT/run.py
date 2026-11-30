"""Scoped adapter evidence vs Git-native logical contracts on one real corpus."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types

PIN="ab8149664182b662453a563161aa89013c806dc9"
HERE=Path(__file__).resolve().parent
W00=HERE.parents[1]/"W00"/"gate"
SYMBOLS=("B7","F2")

def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def project(gitdir):
    def g(*a):
        return subprocess.check_output(["git","--no-replace-objects",f"--git-dir={gitdir}",*a],
                                       text=True,timeout=5)
    assert g("rev-parse","3.1.0^{commit}").strip()==PIN
    assert g("rev-parse","--is-shallow-repository").strip()=="false"
    lines=g("rev-list","--parents",PIN).splitlines()
    graph={s[0]:tuple(s[1:]) for s in map(str.split, lines)}
    assert len(lines)==len(graph)==5375 and sum(len(v)==2 for v in graph.values())==1657
    assert all(len(v)<=2 and all(u in graph for u in v) for v in graph.values())
    return g,graph

def mask(root):
    return digest(("ROLE-GIT-OPAQUE-20261130-v1",root))[:24]

def cohort(x):
    return int(digest(("ROLE-GIT-COHORT-20261130-v1",x))[:8],16)%2

def learner_launcher(tmp):
    sys.path.insert(0,str(W00))
    mod=types.ModuleType("role_w00")
    mod.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),mod.__file__,"exec"),mod.__dict__)
    mod.HERE=Path(tmp)
    shutil.copyfile(HERE/"role_learner.py",mod.HERE/"learner.py")
    return mod

def execute(bound, ver, graph, root, family):
    if not bound or bound["scope"]!=ver:
        return None
    first,second=bound["first"],next(s for s in SYMBOLS if s!=bound["first"])
    def reach(start):
        stack=[start]; got=set()
        while stack:
            x=stack.pop()
            if x not in got:
                got.add(x)
                stack.extend(graph[x].values())
        return got
    if family=="first-parent-chain":
        cur=root
        got=set()
        while cur is not None and cur not in got:
            got.add(cur)
            edges=graph[cur]
            cur=edges.get("single",edges.get(first))
        return got
    if family=="merged-side-exclusive":
        row=graph[root]
        if first not in row or second not in row:
            return None
        return reach(row[second])-reach(row[first])
    raise ValueError(family)

def run(gitdir):
    git,raw=project(gitdir)
    keys={x:mask(x) for x in raw}
    assert len(set(keys.values()))==len(keys)
    merges=sorted(x for x,v in raw.items() if len(v)==2)
    legal=sorted((x for x in merges if cohort(x)==0),key=lambda x:digest(["legal",x]))[:1]
    exams=sorted((x for x in merges if cohort(x)==1),key=lambda x:digest(["exam",x]))[:20]
    assert len(legal)==1 and len(exams)==20 and not set(legal)&set(exams)
    families=("first-parent-chain","merged-side-exclusive")
    out={}
    with tempfile.TemporaryDirectory(prefix="git-role-") as tmp:
        iso=learner_launcher(tmp)
        # First train and freeze every arm. No native terminal queries during training.
        pending={}
        for flip in (0,1):
            labels=SYMBOLS[::1-2*flip]
            graph={keys[x]: {role:keys[p] for role,p in zip(labels if len(ps)==2 else ("single",),ps)}
                   for x,ps in raw.items()}
            ver=digest(dict(source=PIN,adapter_epoch=flip,graph=digest(graph)))
            native_root=legal[0]
            token=keys[native_root]
            for arm in ("scoped-binding","exact-filter","topology-abstain","witness-substitute","withheld"):
                trace=[]; spent=0; frozen=[]
                def broker(msg):
                    nonlocal spent
                    assert not frozen and len(trace)<3
                    if msg["op"]=="probe":
                        assert not trace and msg["merge"]==token and msg["version"]==ver
                        spent+=1
                        # Raw commit header is a separately retrieved public source observation,
                        # not an external task answer. No list of endpoint/terminal outputs.
                        headers=git("cat-file","commit",native_root).split("\n\n",1)[0].splitlines()
                        ordered=[s[7:] for s in headers if s.startswith("parent ")]
                        assert tuple(ordered)==raw[native_root] and len(ordered)==2
                        symbol=next(k for k,p in graph[token].items() if p==keys[ordered[0]])
                        r={"version":ver,"first_symbol":symbol}
                        r["id"]=digest([PIN,token,ver,symbol])
                        if arm=="withheld":
                            r=False
                        trace.append((msg,r))
                        return r
                    assert msg["op"]=="commit"
                    frozen.append(msg["bindings"])
                    trace.append((msg,None))
                    return None
                variant="scoped-binding" if arm=="withheld" else arm
                # Unlabeled slot values for the legal merge are observable. No full graph is
                # necessary to fit the tiny role hypothesis; no structural heuristic claimed.
                iso.child(dict(arm=variant, version=ver, legal_merge=token,
                    allowed_symbols=sorted(SYMBOLS),unlabeled_ports=graph[token]),broker)
                artifact=Path(tmp)/f"arr_{flip}_{arm}.json"
                serial=json.dumps(frozen[0],sort_keys=True,separators=(",",":")).encode()
                artifact.write_bytes(serial)
                pending[(flip,arm)]=(graph,ver,spent,trace,artifact)
        native={}
        for x in exams:
            native[x]={
                families[0]:{keys[y] for y in git("rev-list","--first-parent",x).splitlines()},
                families[1]:{keys[y] for y in git("rev-list",x+"^2","--not",x+"^1").splitlines()},
            }
        for (flip,arm),(graph,ver,spent,trace,artifact) in pending.items():
            bindings=json.loads(artifact.read_bytes())
            assert len(bindings)<=1
            bound=bindings[0] if bindings else None
            calls=[]
            for x in exams:
                for family in families:
                    got=execute(bound,ver,graph,keys[x],family)
                    gold=native[x][family]
                    refused=execute(bound,"old-or-wrong",graph,keys[x],family) is None
                    assert refused
                    calls.append(dict(root=keys[x], family=family, actual_sha=digest(sorted(got)) if got is not None else None,
                       expected_sha=digest(sorted(gold)), expected_size=len(gold),
                       actual_size=len(got) if got is not None else None,
                       outcome="refuse" if got is None else ("exact" if got==gold else "wrong"),
                       wrong_version_refused=refused))
            out[f"{flip}:{arm}"]=dict(spent=spent,trace=trace,artifact_sha=digest(bindings),
                artifact_bytes=len(artifact.read_bytes()),calls=calls,
                outcome=Counter(row["outcome"] for row in calls))
    return dict(source_commit=PIN, graph_nodes=len(raw), merges=len(merges), edges=sum(map(len,raw.values())),
                oracle_calls=2*len(exams), legal=[keys[x] for x in legal], exam_roots=[keys[x] for x in exams],
                oracle_support={f:sum(bool(native[x][f]) for x in exams) for f in families},
                arms=out)
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
