"""Run D1 policies unchanged over separate real Git semantics and native terminal oracle."""
from fractions import Fraction
from functools import lru_cache
import inspect
import json
from pathlib import Path
import subprocess
import sys
import time
import main_lab as d1
import d2_graph as data

REPO=Path(sys.argv[1]).resolve()
PARENT=data.META["lower_snapshot_sha256"]
HERE=Path(__file__).resolve().parent
G01=HERE.parent/"CL-GIT-PROVENANCE"/"learner.py"
D1_FREEZE="dab873dcd043d548d1a782a08f6fd728379a4cd6"
def git(*args):
    return subprocess.check_output(["git","-C",str(REPO),*args],text=True)
@lru_cache(None)
def ancestry(tip):
    return frozenset(git("rev-list",tip).splitlines())
@lru_cache(None)
def native_parents(oid):
    return git("show","-s","--format=%P",oid).strip().split()
def native_truth(cases,graph,_held,secret):
    qualified={}
    for key,typ,req in cases:
        if typ=="ancestry":
            qualified[key]=int(req[1] in ancestry(req[0]))
            continue
        m,_,*v=req
        bit=bool(secret&m)
        if typ=="sides":
            a,b,t=v
            if bit:a,b=b,a
            out=int(t in ancestry(a)-ancestry(b))
        elif typ=="signed":
            a,b=v
            out=(int(b in ancestry(a))-int(a in ancestry(b)))*(-1 if bit else 1)
        elif typ=="directional-edge":
            a,b=v
            if bit:a,b=b,a
            out=int(b in native_parents(a))
        elif typ=="parent-degree":
            out=len(native_parents(v[0]))*(-1 if bit else 1)
        elif typ=="parent-position":
            a,b=v
            parents=native_parents(a)
            out=sum(j for j,ref in enumerate(parents,1) if ref==b)*(-1 if bit else 1)
        else:
            raise ValueError(typ)
        qualified[key]=out
    return qualified
def source_check():
    got=git("rev-parse",data.ROOT+"^{commit}").strip()
    assert got==data.ROOT and git("rev-parse","--is-shallow-repository").strip()=="false"
    lines=git("rev-list","--parents",data.ROOT).splitlines()
    assert data.sha(("\n".join(sorted(lines))+"\n").encode())==data.HASH
    for filename in ("policy_kernel.py","main_worker.py","main_lab.py"):
        baseline=subprocess.check_output(["git","-C",str(HERE),"show",f"{D1_FREEZE}:{d1.repo_rel}/{filename}"])
        assert (HERE/filename).read_bytes()==baseline

class Source:
    data=data
    @staticmethod
    def load_panel():
        global graph,partitions
        graph,partitions=data.load()
        # Override only adapter partition position for the reused D1 driver.
        return graph,[partitions[2],partitions[1],partitions[0]]
    @staticmethod
    def anonymous(graph, cohort):
        return {"rows":list(graph.items()),"source":data.HASH,"repo":data.ROOT}
class D:
    SHA=data.HASH
def assembled_worker():
    old=G01.read_text().split("class Backend:",1)[1].split("\nLOW=",1)[0]
    src=(HERE/"main_worker.py").read_text()
    start=src.index("def terminal(i,s):")
    end=src.index("def entry():")
    terminal=(HERE/"d2_terminal.py").read_text()
    return ((HERE/"policy_kernel.py").read_text()+"\nimport functools,sqlite3,hashlib\nclass Backend:"+old+"\n"+
            src[:start]+terminal+"\n"+src[end:])
def terminal_cases(world,allowed):
    return data.build(world,graph,allowed)

def main():
    d1.repo_rel=str(HERE.relative_to(HERE.parents[4]))
    source_check()
    global git
    native_wall=0
    native_calls=0
    original=git
    def scoped_git(*args):
        nonlocal native_wall,native_calls
        t=time.monotonic()
        try:return original(*args)
        finally:
            native_wall+=time.monotonic()-t
            native_calls+=1
    git=scoped_git
    s=inspect.getsource(d1.main)
    s=s.replace('secret=int(sha(("D1-opaque-mode:"+w)', 'secret=int(sha(("D2-opaque-mode:"+w)')
    a=s.index('        low_text=')
    b=s.index('        iso.HERE=',a)
    s=s[:a]+"        worker=assembled_worker()\n"+s[b:]
    s=s.replace('i=dict(mode="terminal",offers=offers,live=live,cases=jobs,panel=source.anonymous(panel,parts[0]))',
                'i=dict(mode="terminal",offers=offers,live=live,cases=jobs,panel=source.anonymous(panel,parts[0]),source_hash=source.data.SHA,commit=click_pin,lower_digest=PARENT)')
    a=s.index('        io=dict(')
    s=s[:a]+'''        bad_world="on-time"
        jobs=contract_cases(bad_world,parts[0])
        offers,_,_,live=public(bad_world)
        i=dict(mode="terminal",offers=offers,live=live,cases=jobs,panel=source.anonymous(panel,parts[0]),source_hash=source.data.SHA,commit=click_pin,lower_digest="0"*64)
        guard=children(i,files[bad_world,"candidate"])
        guard_answers=guard["messages"][-1]["answer"]
        assert all(v is None for k,v in guard_answers.items() if k.startswith(("old:","new:1:","new:2:")))
        schedule["wrong-dependency"]={"answers":guard_answers,"calls":guard["messages"][-1]["calls"]}
'''+s[a:]
    s=s.replace('    print(encode(io))','    return io')
    globals_ = dict(vars(d1),source=Source,authentic_snapshot=lambda:data.META["settled_G01_lower"],
                    PARENT=PARENT,contract_cases=terminal_cases,truth=native_truth,
                    assembled_worker=assembled_worker,click_pin=data.ROOT)
    Source.data=D
    exec(s,globals_)
    out=globals_["main"]()
    out.update(native_oracle_calls=native_calls,native_oracle_wall_s=native_wall,
               affine_policy_freeze=D1_FREEZE,click_commit=data.ROOT)
    print(data.enc(out))
if __name__=="__main__":
    main()
