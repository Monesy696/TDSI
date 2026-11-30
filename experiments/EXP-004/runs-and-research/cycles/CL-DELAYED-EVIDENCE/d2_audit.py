"""Independent archive graph traversal, not native evaluator or learner."""
from functools import lru_cache
import json
from pathlib import Path
import sys
import d2_graph as g

def audit(path):
    run=json.loads(Path(path).read_bytes())
    graph,splits=g.load()
    assert run["click_commit"]==g.ROOT and run["source_sha256"]==g.HASH
    assert run["snapshot_hash"]==g.META["lower_snapshot_sha256"]
    @lru_cache(None)
    def ancestors(anchor):
        old={anchor}
        stack=[anchor]
        while stack:
            new_nodes=set(graph[stack.pop()])-old
            old.update(new_nodes)
            stack.extend(new_nodes)
        return old
    def native_alternative(typ,v,bit):
        if typ=="ancestry":
            return int(v[1] in ancestors(v[0]))
        if typ=="sides":
            a,b,t=v
            if bit:a,b=b,a
            return int(t in ancestors(a) and t not in ancestors(b))
        if typ=="signed":
            a,b=v
            if bit:a,b=b,a
            return int(b in ancestors(a))-int(a in ancestors(b))
        if typ=="directional-edge":
            a,b=v
            if bit:a,b=b,a
            return int(b in graph[a])
        if typ=="parent-degree":
            return len(graph[v[0]])*(-1 if bit else 1)
        if typ=="parent-position":
            a,b=v
            return next((j for j,p in enumerate(graph[a],1) if p==b),0)*(-1 if bit else 1)
        raise ValueError(typ)
    result={}
    for world,arms in run["worlds"].items():
        scene=run["public"][world]
        job=g.build(world,graph,splits[2])
        secret=int(g.sha(("D2-opaque-mode:"+world).encode())[:2],16)%64
        base={}
        components={}
        for k,typ,req in job:
            if k.startswith("old:"):
                base[k]=native_alternative(typ,req,False)
                continue
            m,_,*row=req
            a,b=(native_alternative(typ,row,x) for x in (False,True))
            base[k]=b if secret&m else a
            c=components.setdefault(m,[0,0])
            c[0]+=1
            c[1]+=a!=b
        assert base==scene["truth"]
        assert all(n==8 and differences>0 for n,differences in components.values())
        assert {base[k] for k in base if k.startswith("old:")}=={0,1}
        result[world]={}
        for arm,v in arms.items():
            accepted=[]
            bought=[]
            costs=[]
            work=0
            epoch_spend=[]
            for phase,stage in enumerate(v["warm"],1):
                records=[(stage["pub"],"full","publisher")]
                for msg in stage["stage"]["messages"][:-1]:
                    k=msg["request"]["key"]; rr=msg["response"]
                    assert rr["status"]=="ok"
                    assert k in scene["actual"][phase] and k not in bought
                    bought.append(k)
                    qty=rr["records"]
                    offer=scene["offers"][k]
                    assert len(qty)==offer["price"] and qty[0]["key"]==k
                    if k=="r":
                        assert phase==3 and qty[0]["parent"]==run["snapshot_hash"] and qty[0]["release"]==2
                    else:
                        v0=offer["vector"]&secret
                        assert qty[0]["bit"]==sum(int(c) for c in bin(v0)[2:])%2
                    records.append((rr,"learn",k))
                for rr,typ,k in records:
                    clear=g.enc(rr["records"]).encode()
                    accepted.append([rr["receipt"],phase,typ,k,len(rr["records"]),len(clear),g.sha(clear)])
                epoch_spend.append(sum(len(rr["records"]) for rr,_,_ in records))
                st=stage["stage"]["messages"][-1]["state"]
                assert stage["bytes"]==len(g.enc(st).encode())
                assert stage["bytes"]<=16384
                assert g.sha(g.enc(st["lower"]).encode())==run["snapshot_hash"]
                assert set(st["raw"])==set(bought)
                now=sum(st["work"].values())
                assert work<=now<=24000
                work=now
            assert accepted==v["ledger"] and sum(epoch_spend)<=9 and max(epoch_spend)<=4
            assert v["expired_read"]=={"status":"menu"}
            term=v["terminal"]["messages"][-1]
            answers=term["answer"]
            assert set(answers)==set(base)
            mismatches=[k for k,a in answers.items() if a is not None and a!=base[k]]
            assert not mismatches
            wins=[m for m in sorted(components) if all(answers[k]==base[k] for k in base if k.startswith(f"new:{m}:"))]
            old=sum(answers[k]==base[k] for k in base if k.startswith("old:"))
            result[world][arm]={"new":wins,"net":len(wins)-int(old!=12),"old_correct":old,
                                "wrong":len(mismatches),"refused":sum(a is None for a in answers.values()),
                                "witnesses":bought,"epoch_total_including_publication":epoch_spend,
                                "worker_logic":work,"wire":sum(r[5] for r in accepted),"terminal_lower_calls":term["calls"],
                                "terminal_disagreements":components}
    v=run["public"]["wrong-dependency"]
    withheld={k for k in v["answers"] if k.startswith(("old:","new:1:","new:2:"))}
    assert len(withheld)==28 and v["calls"]==0 and all(v["answers"][k] is None for k in withheld)
    original=run["worlds"]["on-time"]["candidate"]["terminal"]["messages"][-1]["answer"]
    assert all(v["answers"][k]==original[k] for k in original if k not in withheld)
    counts={arm:sum(a[arm]["net"] for a in result.values()) for arm in ("candidate","ordinary","no-index","no-reserve")}
    return {"worlds":result,"total_net":counts,"wrong_dependency_withheld":len(withheld),
            "wrong_dependency_unchanged_non_dependent":len(original)-len(withheld)}
if __name__=="__main__":
    a,b=map(audit,sys.argv[1:])
    assert a==b
    print(json.dumps(a,indent=2,sort_keys=True))
