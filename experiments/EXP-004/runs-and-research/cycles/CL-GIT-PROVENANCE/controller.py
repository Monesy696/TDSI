import json
import hashlib
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
V=["c9d2e4508cf07be28ebf60dc89fbe03dd615d88f","3f2915bb95ab2c312ba8ec50ad4f5feecd8d2ce5","2c595a75378ff0a72f25cd442926fc5d0e2a36f2"]

def git(*args):
    return subprocess.check_output(["git",*args],text=True).splitlines()

def rows(v):
    return sorted((e[0],e[1:]) for e in map(str.split,git("rev-list","--parents",v)))

def key(x): return hashlib.sha256(iso.encoded(x)).hexdigest()

def true_lo(query):
    x=subprocess.run(["git","merge-base","--is-ancestor",query[1],query[0]])
    assert x.returncode in (0,1)
    return x.returncode==0

def true_up(q):
    return true_lo((q[0],q[2])) and not true_lo((q[1],q[2]))

def anchors(table,v):
    p=dict(table)[v]
    assert len(p)==2
    return p

def run(tables,low_pool,upper_pool,tests,arm):
    payments=[]
    state={}
    trace=[]
    for epoch,g in enumerate(tables):
        plan=dict(engine="sql" if arm=="ordinary" else "index",version=V[epoch],
                  mask=arm=="deprived",rows=g)
        def invoke(phase,args=None,snapshot=None,coach=None):
            nonlocal payments
            seen=[]
            out=[]
            blocked=0
            payload=dict(plan,phase=phase,previous=(None if snapshot is None else snapshot["epoch"]),
                         restore=snapshot is not None,**(args or {}))
            def call(o):
                nonlocal blocked
                if o["op"]=="ask":
                    assert coach is not None
                    assert o["q"] in payload["pool"] and o["q"] not in seen
                    seen.append(o["q"])
                    assert len(seen)<=5 and len(payments)<10
                    t=coach(o["q"])
                    payments.append(dict(epoch=epoch,phase=phase,q=o["q"],value=t))
                    return {"value":t}
                if o["op"]=="forbidden-score":
                    assert phase=="apply"
                    blocked+=1
                    return None
                if o["op"]=="out":
                    out.append(o)
                    return None
                raise RuntimeError(o)
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/"state.json"
                if snapshot is not None: f.write_bytes(iso.encoded(snapshot))
                iso.child(payload,call,f if snapshot is not None else None)
            assert len(out)==1
            if phase=="apply": assert blocked==1 and out[0]["canary"] is True
            trace.append(dict(epoch=epoch,phase=phase,blocking=blocked,
                              payload_bytes=len(iso.encoded(payload)),
                              snapshot_bytes=0 if snapshot is None else len(iso.encoded(snapshot)),
                              result=out[0]))
            return out[0]
        if epoch in (0,1):
            mode="fit-old" if epoch==0 else "fit-up"
            res=invoke(mode,dict(pool=low_pool if epoch==0 else upper_pool),
                       state or None,true_lo if epoch==0 else true_up)
            state=dict(epoch=V[epoch],old=res["old"],up=res["up"])
        else:
            assert state["epoch"]==V[epoch-1]
        tested=invoke("apply",dict(inputs=tests[epoch]),state)
        assert tested["input_version"]==V[epoch]
        if epoch==2 and state["up"] is not None:
            bad=dict(state,up=dict(state["up"],depends="0"*64))
            neg=invoke("apply",dict(inputs=dict(low=[],up=tests[epoch]["up"][:5])),bad)
            assert neg["high"]==[None]*5
    return dict(payments=payments,trace=trace)

def main():
    wall,cpu=time.monotonic(),time.process_time()
    tables=[rows(v) for v in V]
    for a,b in zip(tables,tables[1:]):
        assert all(dict(b).get(x)==p for x,p in a)
    train,test1,test2=[anchors(g,v) for g,v in zip(tables,V)]
    node0=[a for a,_ in tables[0]]
    split=lambda a:int(a[:4],16)%2
    train_nodes=[a for a in node0 if split(a)==0]
    test_nodes=[a for a in node0 if split(a)==1]
    root_alias=[a for a in train if a not in test1+test2]
    assert len(root_alias)==2 and all(a not in train for a in test1+test2)
    # Only supply the v0 lower fit with two older fixture roots, never terminals.
    low_pool=[[a,b] for a in train for b in train_nodes]
    up_pool=[[a,b,n] for a,b in (train,train[::-1]) for n in node0]
    tests=[]
    for e,g in enumerate(tables):
        roots=[a for a in test1 if a in dict(g)]
        if not roots:
            # First new phase has not acquired either future branch: use v0 merge itself.
            roots=[V[0]]
        low=[[a,n] for a in roots for n in test_nodes]
        upper=[]
        for group in ([] if e==0 else [test1] if e==1 else [test1,test2]):
            upper.extend([[a,b,n] for a,b in (group,group[::-1]) for n,_ in g])
        tests.append(dict(low=low,up=upper))
    # Terminal truth methods (bulk native Git), never issued to learners.
    roots={q[0] for t in tests for q in t["low"]}|{v for t in tests for q in t["up"] for v in q[:2]}
    answers={r:set(git("rev-list",r)) for r in sorted(roots)}
    gold=[dict(low=[b in answers[a] for a,b in t["low"]],
                 up=[n in answers[a] and n not in answers[b] for a,b,n in t["up"]]) for t in tests]
    records={a:run(tables,low_pool,up_pool,tests,a) for a in ("candidate","ordinary","deprived")}
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    print(iso.encoded(dict(versions=V,graphs=tables,test=tests,gold=gold,records=records,
                          physical=dict(wall=time.monotonic()-wall,cpu=time.process_time()-cpu,
                          child_cpu=usage.ru_utime+usage.ru_stime,max_child_rss=usage.ru_maxrss))).decode())

if __name__=="__main__": main()
