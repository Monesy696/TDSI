"""Costed legal observations, crossed fitting, held-out terminal evaluation."""
from pathlib import Path
import hashlib
import itertools
import json
import random
import resource
import sys
import tempfile
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
MODES=("raw","greedy","exact")
SEEDS=(60631,60632,60633,60634,60635,60636)
CASES={
 "entry":([[1,2,3,1],[1,4,5,2],[1,2,4,8]],[2,3,5],9),
 "mix":([[1,2,3,2],[4,8,12,4],[1,4,5,1]],[2,2,6],8),
 "ceiling":([[1,2,3,1],[4,2,6,4],[1,2,4,7]],[2,3,4],9),
}
KINDS={"fit_table","load_table","representation","planning","fit_target","compile"}
WORK=18000

def parity(x,y):
    return sum(1 for i in range(4) if x&(1<<i) and y&(1<<i))%2

def ask(p,ledger,key,snap=None,truth=None,menu=None):
    seen=[]; funded=set(); spent=0; events=[]; out=[]
    assert ledger.charge(key,"packet",len(iso.encoded(p)),WORK)
    def handle(m):
        nonlocal spent
        assert not out
        op=m["op"]
        reply=None
        if op=="work":
            k,n=m["k"],m["n"]
            assert k in KINDS and type(n) is int and n>0
            reply={"ok":ledger.charge(key,k,n+1,WORK)}
            assert reply["ok"],("work cap",key,k,n)
        elif op=="sample":
            i=m["i"]
            assert type(i) is int and 0<=i<len(menu) and i not in seen
            group,x,cost=menu[i]
            pricing=cost+(p["fees"][group] if group not in funded else 0)
            assert spent+pricing<=p["budget"]
            assert ledger.charge(key,"query",pricing,WORK)
            spent+=pricing
            funded.add(group)
            seen.append(i)
            reply={"y":truth[x//8]}
        else:
            assert op=="submit"
            out.append(m["out"])
        events.append([m,reply])
        return reply
    iso.child(p,handle,snap)
    assert len(out)==1
    if menu is not None: assert out[0]==seen
    return {"events":events,"out":out[0],"spend":spent}

def run(seed):
    rng=random.Random(seed)
    mapping=list(range(16));rng.shuffle(mapping)
    weight=rng.randrange(1,16)
    truth=[parity(z,weight) for z in mapping]
    raw=[[i*8+rng.randrange(2),v] for i,v in enumerate(mapping)]
    rng.shuffle(raw)
    ledger=iso.Ledger(WORK)
    assert ledger.charge("source","annotations",len(raw)*3,WORK)
    bank=ask({"mode":"source","raw":raw},ledger,"source")
    table=bank["out"]
    assert table==mapping
    blob=iso.encoded(table)
    assert ledger.charge("source","snapshot_write",len(blob),WORK)
    outcomes={}
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"frozen";f.write_bytes(blob)
        for k,(kind,fees,cap) in CASES.items():
            menu=[]
            for group,arr in enumerate(kind):
                for j,z in enumerate(arr):
                    code=mapping.index(z)*8+2+j
                    price=1 if k!="ceiling" or group!=1 else 2
                    menu.append([group,code,price])
            trials={}
            for arm in MODES:
                meter=iso.Ledger(WORK)
                assert meter.charge("acquisition","paid_source",ledger.spent,WORK)
                public={"mode":arm,"menu":menu,"fees":fees,"budget":cap}
                take=ask(public,meter,"selection",f if arm!="raw" else None,truth,menu)
                stream=[[menu[i][1],truth[menu[i][1]//8]] for i in take["out"]]
                results={}
                for mode in ("fit_retain","fit_rebuild"):
                    account=iso.Ledger(WORK)
                    res=ask({"mode":mode,"raw":raw,"stream":stream},account,"replay",f if mode=="fit_retain" else None)
                    results[mode]={"fit":res,"work":account.spent,"ledger":account.events}
                assert all(meter.spent+item["work"]<=WORK for item in results.values())
                assert results["fit_retain"]["fit"]["out"]==results["fit_rebuild"]["fit"]["out"]
                trials[arm]={"work_through_query":meter.spent,"ledger":meter.events,"take":take,"stream":stream,"cross":results}
            outcomes[k]={"menu":menu,"fees":fees,"budget":cap,"trials":trials}
        assert f.read_bytes()==blob
    return {"seed":seed,"source":raw,"source_worker":bank,"source_cost":ledger.spent,
            "source_ledger":ledger.events,"frozen_sha":hashlib.sha256(blob).hexdigest(),
            "mapping":mapping,"weight":weight,"targets":outcomes}

def finish(world):
    for case in world["targets"].values():
        for t in case["trials"].values():
            held=set(range(16))-{x//8 for x,y in t["stream"]}
            for r in t["cross"].values():
                pred=r["fit"]["out"]["prediction"]
                if pred is not None:
                    assert len(pred)==16 and set(pred)<={0,1}
                    bad=sum(pred[x]!=parity(world["mapping"][x],world["weight"]) for x in held)
                    state="valid" if bad==0 else "wrong"
                else:
                    bad=0
                    state="refused"
                r["verdict"]={"state":state,"opportunities":len(held),"wrong":bad}
    valid_old=[w for case in world["targets"].values() for w in case["trials"].values() if w["cross"]["fit_retain"]["verdict"]["state"]=="valid"]
    assert valid_old
    probe=valid_old[0]["cross"]["fit_retain"]["fit"]["out"]["prediction"]
    assert all((1-p)!=parity(z,world["weight"]) for p,z in zip(probe,world["mapping"]))
    assert all(v["cross"]["fit_retain"]["verdict"]["state"]=="refused"
               for v in world["targets"]["ceiling"]["trials"].values())

def main():
    start=time.monotonic()
    worlds=[run(s) for s in SEEDS]
    for w in worlds: finish(w)
    a,b=[resource.getrusage(i) for i in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    print(json.dumps({"worlds":worlds,"physical":{"wall_s":time.monotonic()-start,
        "cpu_s":a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime,"rss":a.ru_maxrss,"child_rss":b.ru_maxrss}},
        sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
