"""Read frozen-run artifacts only; no learner or controller imports."""
from collections import Counter
import hashlib
import json
import sys


def pathcounts(n, arcs):
    out=[]
    for s in range(n):
        counts=[0]*n
        stack=[s]
        while stack:
            u=stack.pop()
            counts[u]+=1
            stack.extend(v for a,v in arcs if a==u)
        out.append(counts)
    return out


def blob(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def analyse(a,b):
    assert a["worlds"] == b["worlds"], "replay mismatch"
    worlds=a["worlds"]
    assert set(worlds)=={"chain-x","chain-y","fork-x","fork-y"}
    stats={arm:Counter() for arm in ("support","local","full","refuse","stale")}
    details={}
    for name,x in worlds.items():
        n,arcs=x["n"],x["edges"]
        ev=x["event"]
        after=[e for e in arcs if e!=ev["remove"]]
        assert len(arcs)-len(after)==1 and ev["from_version"]==1 and ev["to_version"]==2
        pre,post=pathcounts(n,arcs),pathcounts(n,after)
        u,v=ev["remove"]
        calls=x["calls"]
        assert len(calls)==n*(n-1)+2
        assert {tuple(p) for p in calls[:-2]}=={(2,i,j) for i in range(n) for j in range(n) if i!=j}
        assert calls[-2:]==[[1,u,v],[2,n,0]]
        details[name]={}
        for arm,k in x["arms"].items():
            s=Counter()
            nodes=[k["build"]["node"],k["revision"]["node"]]
            for idx,o in enumerate(nodes):
                raw=blob(o)
                assert hashlib.sha256(raw).hexdigest()==k["sha"][idx]
                assert len(raw)==k["bytes_written"][idx] and o["version"]==idx+1
                assert o["arm"]==arm and o["n"]==n
                if arm=="support":
                    assert o["rows"]==[pre,post][idx]
            s["v1_bytes"],s["v2_bytes"]=k["bytes_written"]
            assert k["revision"]["read_bytes"]==s["v1_bytes"] and k["terminal"]["read_bytes"]==s["v2_bytes"]
            s["source_rows"],s["delete_events"],s["calls"]=len(arcs),1,len(calls)
            vals=k["terminal"]["answers"]
            assert vals[-2:]==["denied","denied"]
            s["denied"]=2
            for (_,i,j),got,want in zip(calls[:-2],vals[:-2],x["expected"][:-2],strict=True):
                assert want is bool(post[i][j])
                change=("changed" if bool(pre[i][j])!=want else "retained_true" if want else "retained_false")
                outcome=("exact" if got is want else "refusal" if got=="unknown" else "wrong")
                s[outcome]+=1
                s[change+"_"+outcome]+=1
            if arm=="support":
                assert k["build"]["cost"]["count_cell_additions"]==n*len(arcs)
                assert k["revision"]["cost"]["count_cell_subtract_products"]==sum(bool(row[u]) for row in pre)*sum(bool(y) for y in pre[v])
            if arm in ("local","full"):
                affected=[i for i in range(n) if pre[i][u] or arm=="full"]
                assert k["revision"]["cost"]["recomputed_rows"]==len(affected)
                assert k["revision"]["cost"]["dfs_arc_visits"]==sum(bool(post[i][a]) for i in affected for a,_ in after)
            for stage in ("build","revision"):
                for key,cost in k[stage]["cost"].items():
                    s[stage+"_"+key]+=cost
            details[name][arm]=dict(s)
            stats[arm].update(s)
    for stem in ("chain-","fork-"):
        x,y=(worlds[stem+suffix] for suffix in ("x","y"))
        assert x["expected"]!=y["expected"] and x["calls"]==y["calls"] and x["event"]==y["event"]
        for arm in ("stale","refuse"):
            lhs,rhs=x["arms"][arm],y["arms"][arm]
            assert blob(lhs["build"]["node"])==blob(rhs["build"]["node"])
            for key in ("sha","bytes_written","revision","terminal"):
                assert lhs[key]==rhs[key], (stem,arm,key)
    return dict(methods={k:dict(v) for k,v in stats.items()},per_world=details,
                replay_worlds_equal=True,external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
