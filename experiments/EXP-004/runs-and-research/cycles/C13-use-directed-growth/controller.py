import hashlib
import itertools
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
N=24
ARMS=("use","ordinary","flat")
BRIDGES=[4,5,6,7,16,17,18,19]
ANCHORS=[8,9,20,21]
IPC={"to_child_bytes":0,"from_child_bytes":0,"spawned":0}


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def sha(x):
    return hashlib.sha256(x).hexdigest()


def fixture(family):
    arcs=[]
    wiring=([8,None,9,8,20,None,21,20] if family=="local" else [20,8,21,None,8,20,9,None])
    for a in (0,12):
        for x in range(4):
            options=(4,5,7) if x%2==0 else (5,6,7)
            arcs.extend((a+x,a+b) for b in options)
        arcs.extend((a+x,a+y) for x,y in ((8,10),(8,11),(9,11),(0,10),(2,10)))
    return sorted(arcs),dict(zip(BRIDGES,wiring,strict=True))


def targets(train):
    starts=(0,1,12,13) if train else (2,3,14,15)
    return list(itertools.product(starts,(10,11,22,23)))


def weight(s,t,focus):
    return 5 if s//12==t//12==focus else 1


def workload(focus,epoch):
    pairs=targets(True)
    if epoch==2:
        pairs=list(reversed(pairs))
    return [list(p) for p in pairs for k in range(weight(*p,focus))]


def one(inp,path=None,callback=None):
    acc=[]
    IPC["spawned"]+=1
    IPC["to_child_bytes"]+=len(enc(inp))+1
    def accept(m):
        IPC["from_child_bytes"]+=len(enc(m))+1
        if set(m)=={"probe"}:
            assert callback and not acc
            r=callback(m["probe"])
            IPC["to_child_bytes"]+=len(enc(r))+1
            return r
        assert not acc
        acc.append(m)
        return None
    iso.child(inp,accept,path)
    assert len(acc)==1
    return acc[0]


def snapshot(path,obj):
    raw=enc(obj)
    path.write_bytes(raw)
    return dict(sha=sha(raw),size=len(raw))


def route_ok(answer,s,t,arcs,tape,hidden):
    if answer is None:
        return "refused"
    if not isinstance(answer,list) or len(answer)!=3:
        return "wrong"
    left,bridge,right=answer
    if not left or not right or not isinstance(bridge,list) or len(bridge)!=2:
        return "wrong"
    x,y=bridge
    if not (left[0]==s and right[-1]==t and left[-1]==x and right[0]==y
            and hidden.get(x)==y and [x,y] in tape and len(left)+len(right)-1<=5):
        return "wrong"
    for seq in (left,right):
        if any(e not in arcs for e in zip(seq,seq[1:])):
            return "wrong"
    return "exact"


def cert_lower(index,arcs):
    reach={(i,i) for i in range(N)}|set(arcs)
    for k in range(N):
        reach|={(i,j) for i in range(N) for j in range(N) if (i,k) in reach and (k,j) in reach}
    for i,j in itertools.product(range(N),repeat=2):
        p=index["paths"][i][j]
        if p is None:
            assert (i,j) not in reach
        else:
            assert (i,j) in reach and p[0]==i and p[-1]==j
            assert all(e in arcs for e in zip(p,p[1:]))


def main():
    started=time.monotonic()
    results={}; total_paid=0
    for family,focus in itertools.product(("local","cross"),range(2)):
        arcs,hidden=fixture(family)
        scope="V-"+family
        base=one(dict(phase="build",n=N,arcs=arcs,scope=scope))
        cert_lower(base["node"],arcs)
        assert base["node"]["v"]==0 and base["node"]["paid"]==[]
        pairs=targets(False)
        assert not set(pairs)&set(targets(True))
        runs={}
        with tempfile.TemporaryDirectory(prefix="c13-") as d:
            p=[Path(d)/f"v{v}.json" for v in range(3)]
            meta=snapshot(p[0],base["node"])
            for arm in ARMS:
                seen=[]; updates=[]; snaps=[meta]
                for epoch in (1,2):
                    queries=[]
                    def ask(b):
                        nonlocal total_paid
                        if (type(b) is not int or b not in BRIDGES or b in seen or
                            len(queries)>=2 or total_paid>=48):
                            raise ValueError("illegal observation")
                        seen.append(b); queries.append([b,hidden[b]])
                        total_paid+=1
                        return {"b":b,"out":hidden[b]}
                    req=workload(focus,epoch)
                    data=dict(phase="revise",v=epoch,scope=scope,arm=arm,salt=family,
                              bridges=BRIDGES,anchors=ANCHORS,requests=req,sha=snaps[-1]["sha"])
                    updated=one(data,p[epoch-1],ask)
                    assert [q[0] for q in queries]==[updated["reserve"],updated["target"]]
                    assert updated["node"]["v"]==epoch and updated["node"]["paths"]==base["node"]["paths"]
                    assert updated["node"]["paid"]==[q for u in updates for q in u["queries"]]+queries
                    assert updated["read_bytes"]==snaps[-1]["size"]
                    snaps.append(snapshot(p[epoch],updated["node"]))
                    updates.append(dict(requests=req,queries=queries,child=updated))
                checks=[]
                for epoch in range(3):
                    calls=[[scope,epoch,s,t] for s,t in pairs]
                    calls.extend([[scope,epoch-1,*pairs[0]],["wrong",epoch,*pairs[0]]])
                    applied=one(dict(phase="apply",sha=snaps[epoch]["sha"],calls=calls),p[epoch])
                    assert applied["read_bytes"]==snaps[epoch]["size"]
                    assert applied["answers"][-2:]==["denied","denied"]
                    assert sha(p[epoch].read_bytes())==snaps[epoch]["sha"]
                    tape=[q for u in updates[:epoch] for q in u["queries"]]
                    marks=[route_ok(ans,s,t,set(arcs),tape,hidden)
                           for (s,t),ans in zip(pairs,applied["answers"][:-2],strict=True)]
                    checks.append(dict(calls=calls,applied=applied,marks=marks))
                runs[arm]=dict(metadata=snaps,updates=updates,checks=checks)
        results[family+"-"+str(focus)]=dict(family=family,focus=focus,arcs=arcs,
            hidden=hidden,base=base,arms=runs,targets=pairs,weights=[weight(*p,focus) for p in pairs])
    assert total_paid==48 and IPC["spawned"]==64
    sr,cr=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=results,paid=total_paid,ipc=IPC,physical=dict(wall_s=time.monotonic()-started,
        cpu_s=sr.ru_utime+sr.ru_stime+cr.ru_utime+cr.ru_stime,
        rss_kib=sr.ru_maxrss,child_rss_kib=cr.ru_maxrss))).decode())


if __name__=="__main__":
    main()
