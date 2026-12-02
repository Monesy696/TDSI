"""Detached analytical recomputation of path support, policy choice and cost."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def dist(n,arcs):
    d=[[0 if i==j else n+1 for j in range(n)] for i in range(n)]
    for i,j in arcs:
        d[i][j]=1
    for k,i,j in itertools.product(range(n),repeat=3):
        d[i][j]=min(d[i][j],d[i][k]+d[k][j])
    return d


def route_supported(d,tape,p):
    s,t=p
    return any(a is not None and d[s][b]+1+d[a][t]<=5 for b,a in tape)


def audit(a,b):
    assert all(a[k]==b[k] for k in ("worlds","paid","ipc"))
    assert a["paid"]==48 and a["ipc"]["spawned"]==64
    by_world={}
    total={arm:{str(t):Counter() for t in range(3)} for arm in ("use","ordinary","flat")}
    counts={arm:Counter() for arm in total}
    for key,w in a["worlds"].items():
        n=24
        d=dist(n,w["arcs"])
        hidden={int(k):v for k,v in w["hidden"].items()}
        all_b=list(hidden)
        anchors=(8,9,20,21)
        pairs=[tuple(p) for p in w["targets"]]
        assert len(set(pairs))==16
        own=w["weights"]
        off=[5 if s//12==t//12==1-w["focus"] else 1 for s,t in pairs]
        assert own==[5 if s//12==t//12==w["focus"] else 1 for s,t in pairs]
        stats={}
        for arm,r in w["arms"].items():
            ids=set()
            tape=[]; reserve_tape=[]; previous=set(); stages=[]
            cost=Counter()
            s0=r["metadata"][0]
            size=len(enc(w["base"]["node"]))
            sha=hashlib.sha256(enc(w["base"]["node"])).hexdigest()
            assert s0=={"size":size,"sha":sha}
            for epoch in (0,1,2):
                if epoch:
                    u=r["updates"][epoch-1]
                    x=u["child"]
                    work=Counter(map(tuple,u["requests"]))
                    assert not set(work)&set(pairs) and set(work)=={(s,t) for s in (0,1,12,13) for t in (10,11,22,23)}
                    assert all(weight==(5 if s//12==t//12==w["focus"] else 1) for (s,t),weight in work.items())
                    for f,(bb,a1) in zip(("reserve","target"),u["queries"],strict=True):
                        assert x[f]==bb and bb in hidden and bb not in ids and a1==hidden[bb]
                        avail=set(all_b)-ids
                        def h(k):
                            return hashlib.sha256(enc([w["family"],epoch,f,k])).hexdigest()
                        if f=="reserve":
                            assert bb==min(avail,key=h)
                            reserve_tape.append([bb,a1])
                        else:
                            left=[p for p in work if not route_supported(d,tape,p)]
                            want={k:sum((1 if arm=="flat" else work[p]) for p in left for a2 in anchors
                                         if route_supported(d,[(k,a2)],p)) for k in avail}
                            assert dict(sorted((int(k),v) for k,v in x["scores"].items()))==want
                            assert sorted(map(tuple,x["outstanding"]))==sorted(left)
                            assert bb==min(avail,key=lambda k:(-want[k],h(k)))
                            assert x["potential_tests"]==len(avail)*len(left)*len(anchors)
                            cost["potential_tests"]+=x["potential_tests"]
                            cost["table_cells"]+=x["table_cells"]
                        ids.add(bb); tape.append([bb,a1])
                    assert x["node"]["paid"]==tape and x["node"]["paths"]==w["base"]["node"]["paths"]
                    assert x["work_base_hits"]==[d[s][t]<=n-1 for s,t in u["requests"]]
                    assert x["read_bytes"]==r["metadata"][epoch-1]["size"]
                    raw=enc(x["node"])
                    assert r["metadata"][epoch]=={"size":len(raw),"sha":hashlib.sha256(raw).hexdigest()}
                    cost["update_read_bytes"]+=x["read_bytes"]
                    cost["update_write_bytes"]+=len(raw)
                    cost["update_lower_calls"]+=x["lower_calls"]
                    cost["work_base_calls"]+=len(u["requests"])
                    cost["paid"]+=2
                    cost["null"]+=sum(v is None for _,v in u["queries"])
                t=r["checks"][epoch]
                got=t["applied"]["answers"]
                assert got[-2:]==["denied"]*2 and len(got)==18
                assert t["applied"]["read_bytes"]==r["metadata"][epoch]["size"]
                assert [tuple(c[2:]) for c in t["calls"][:-2]]==pairs
                cost["terminal_read_bytes"]+=t["applied"]["read_bytes"]
                cost["terminal_lower_calls"]+=t["applied"]["lower_calls"]
                yes=set()
                for i,(p,answer,mark) in enumerate(zip(pairs,got[:-2],t["marks"],strict=True)):
                    support=route_supported(d,tape,p)
                    if answer is not None:
                        l,m,h=answer
                        assert m in tape and m[1]==hidden[m[0]] and len(l)+len(h)-1<=5
                        assert [l[0],h[-1]]==list(p) and [l[-1],h[0]]==m
                        for path in (l,h):
                            assert all(d[i][j]==1 for i,j in zip(path,path[1:]))
                        yes.add(i)
                    assert (answer is not None)==support
                    assert mark==("exact" if support else "refused")
                now=dict(exact=len(yes),refused=len(pairs)-len(yes),wrong=0,denied=2,
                    newly=len(yes-previous),lost=len(previous-yes),own_weight=sum(own[i] for i in yes),
                    off_weight=sum(off[i] for i in yes),reserve_only_supported=sum(route_supported(d,reserve_tape,p) for p in pairs))
                previous=yes
                stages.append(now)
                total[arm][str(epoch)].update(now)
            stats[arm]=dict(stages=stages,queries=[u["queries"] for u in r["updates"]],cost=cost)
            counts[arm].update(cost)
        for k in ("metadata","checks"):
            assert w["arms"]["use"][k]==w["arms"]["ordinary"][k]
        assert stats["use"]["queries"]==stats["ordinary"]["queries"]
        stats["full_map_possible"]=sum(route_supported(d,list(hidden.items()),p) for p in pairs)
        by_world[key]=stats
    differences={}
    for f in ("local","cross"):
        w0,w1=(by_world[f+"-"+str(j)] for j in range(2))
        assert w0["flat"]["queries"]==w1["flat"]["queries"]
        differences[f]=[n0[1][0]!=n1[1][0] for n0,n1 in zip(w0["use"]["queries"],w1["use"]["queries"],strict=True)]
    return dict(stages=total,counts=counts,by_world=by_world,demand_reversal_changes_target=differences,
                replay_exact_logical=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(audit(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
