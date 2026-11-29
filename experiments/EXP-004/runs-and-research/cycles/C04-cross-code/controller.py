"""Truth, post-exit terminal checking and source/target data isolation."""
from pathlib import Path
import json
import hashlib
import random
import resource
import tempfile
import sys
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
SEEDS=(14041,14042,14043,14044)
ARMS=("quotient","ordinary","nosource")
CAP=22000
MARK={0,1,3}
UNITS={"source_signatures","source_grouping","source_certify","native","edge_build",
       "constraint","union_root","class_index","quotient_edges","load_snapshot",
       "source_cycle","phase_checks","pipeline"}

def graph(seed,lengths,fragmented=False,drift=False):
    rng=random.Random(seed)
    ids=list(range(sum(lengths)))
    rng.shuffle(ids)
    levels=[]
    cls=[None]*len(ids)
    for c,n in enumerate(lengths):
        levels.append(ids[:n]);ids=ids[n:]
        for k in levels[-1]: cls[k]=c
    a,v=[None]*len(cls),[None]*len(cls)
    for c,group in enumerate(levels):
        forwards=levels[(c+1)%7]
        off=rng.randrange(len(forwards)) if not fragmented else int(c==6)
        for j,node in enumerate(group):
            a[node]=forwards[(j+off)%len(forwards)]
            v[node]=node if fragmented else group[(j+1)%len(group)]
    if drift:
        a[levels[0][0]]=levels[2][0]
    return {"a":a,"n":v},cls,levels

def transact(tag,p,phase_truth,ledger,snap=None,limit=9000):
    # Public learner packet is hashed in archive. World cls/R spec never goes to target.
    seen=set()
    logs=[]
    result=[]
    terminal=False
    if not ledger.charge(tag,"packet_bytes",len(iso.encoded(p)),limit):
        return {"status":"budget","result":None,"public":p,"log":logs}
    def handle(event):
        nonlocal terminal
        assert not terminal
        reply=None
        op=event["op"]
        if op=="charge":
            k,n=event["k"],event["n"]
            assert k in UNITS and type(n) is int and n>0
            reply={"ok":ledger.charge(tag,k,n+1,limit)}
            if not reply["ok"]:
                terminal=True
        elif op=="probe":
            i=event["i"]
            allowed=[0,p["graph"]["a"][0],p["graph"]["a"][p["graph"]["a"][0]]][:p["probe_cap"]]
            assert type(i) is int and i in allowed and i not in seen
            seen.add(i)
            assert ledger.charge(tag,"legal_marker",3,limit)
            reply={"bit":int(phase_truth[i] in MARK)}
        else:
            assert op=="submit"
            result.append(event["payload"])
            terminal=True
        logs.append({"request":event,"reply":reply})
        return reply
    iso.child(p,handle,snap)
    assert terminal
    return {"status":"submitted" if result else "budget","result":result[0] if result else None,
            "public":p,"log":logs}

def check_source(table,classes,r):
    if not table: return False
    mapping=table["source_map"]
    assert len(mapping)==len(classes)
    exact={phase:{mapping[i] for i,c in enumerate(classes) if c==phase} for phase in range(7)}
    if not all(len(xs)==1 for xs in exact.values()) or len(set.union(*exact.values()))!=7: return False
    proj={k:next(iter(v)) for k,v in exact.items()}
    return all(table["table"][proj[p]]=={"marker":int(p in MARK),"a":proj[(p+1)%7],"r":proj[r[p]]}
               for p in range(7))

def world_run(seed,training_bank):
    r=training_bank["r"]
    sizes=[2+(seed+j*2)%3 for j in range(7)]
    g,cls,_=graph(seed+600,sizes)
    drift,drift_cls,_=graph(seed+600,sizes,drift=True)
    fragment,fragment_cls,_=graph(seed+800,[3]*7,fragmented=True)
    fixtures=[("anchored",g,cls,3),("no_marker",g,cls,0),
              ("drift",drift,drift_cls,3),("fragmented",fragment,fragment_cls,3)]
    rows=[]
    accounts={}
    with tempfile.TemporaryDirectory() as tmp:
        snap=Path(tmp)/"frozen.json"
        raw=iso.encoded(training_bank["capability"])
        snap.write_bytes(raw)
        for mode in ARMS:
            meter=iso.Ledger(CAP)
            if mode!="nosource":
                assert meter.charge("acquisition","actual_paid_source",training_bank["cost"],CAP)
            for k,adj,phase,probes in fixtures:
                obs={"mode":mode,"graph":adj,"probe_cap":probes}
                trial=transact(k,obs,phase,meter,snap if mode!="nosource" else None)
                rows.append({"kind":k,"mode":mode,"row":trial,"hidden_class":phase})
            accounts[mode]={"total":meter.spent,"ledger":meter.events}
        assert snap.read_bytes()==raw
    return {"seed":seed,"source":training_bank,"rows":rows,"accounts":accounts,
            "frozen_sha":hashlib.sha256(raw).hexdigest()}

def source(seed):
    g,cls,lv=graph(seed,[2]*7)
    r=list(range(7))
    random.Random(seed+1200).shuffle(r)
    # Arbitrary permutation supervised in source, no final task examples in target.
    packet={"mode":"teacher","graph":g,"marker":[int(i in MARK) for i in cls],
            "r":[lv[r[c]][(i+seed)%2] for i,c in enumerate(cls)]}
    bank=iso.Ledger(5000)
    assert bank.charge("training","source_teacher_reads",2*len(cls),5000)
    row=transact("training",packet,None,bank)
    cap=row["result"]
    assert check_source(cap,cls,r)
    assert bank.charge("training","persist_snapshot",len(iso.encoded(cap)),5000)
    return {"r":r,"class":cls,"row":row,"capability":cap,"events":bank.events,"cost":bank.spent}

def score(row,r):
    phase=row["hidden_class"]
    kind=row["kind"]
    trial=row["row"]
    if trial["status"]=="budget":
        return {"native":False,"status":"budget"}
    ans=trial["result"]
    g=trial["public"]["graph"]
    native=ans["native"]==[g["a"][g["a"][i]] for i in range(len(phase))]
    if ans["result"] is None:
        return {"native":native,"status":"refused"}
    # Independent latent reference, not execute learner-defined projection.
    expected=[int(r[(x+2)%7] in MARK) for x in phase]
    status="valid" if kind!="drift" and ans["result"]==expected else "wrong"
    return {"native":native,"status":status}

def main():
    start=time.monotonic()
    worlds=[world_run(seed,source(seed)) for seed in SEEDS]
    for w in worlds:
        for row in w["rows"]:
            row["score"]=score(row,w["source"]["r"])
            assert row["score"]["native"]
            if row["kind"] in ("no_marker","drift"):
                assert row["score"]["status"]=="refused"
    a,b=[resource.getrusage(i) for i in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    print(json.dumps({"worlds":worlds,"physical":{"wall":time.monotonic()-start,
            "cpu":a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime,"self_rss_kib":a.ru_maxrss,
            "child_rss_kib":b.ru_maxrss}},sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
