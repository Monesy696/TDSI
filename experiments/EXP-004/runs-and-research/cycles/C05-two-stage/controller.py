"""Two measured stages, evidence replay and isolated terminal checker."""
import hashlib
import itertools
import json
from pathlib import Path
import random
import resource
import sys
import tempfile
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
SEEDS=(55031,55032,55033,55034,55035,55036)
ARMS=("retain","rebuild","hybrid","flat")
UNITS={"fit","eliminate","substitute","transform","compile","load_snapshot","write_model"}
CAP=35000

def latent(x,slopes,bias):
    active={i for i in range(8) if (x>>i)&1}
    return [(len(active.intersection({i for i in range(8) if (slopes[j]>>i)&1}))+bias[j])%2
            for j in range(2)]

def downstream(x,c,slopes,bias,shift):
    if shift:
        return ((x>>6)&1)^(((x>>3)&1)*((x>>5)&1))
    a,b=latent(x,slopes,bias)
    return (a*b+c[0]+c[1]*a+c[2]*b)%2

def eval_terms(terms,x,degree):
    present=frozenset(i for i in range(8) if x&(1<<i))
    assert terms==sorted(set(terms))
    total=0
    for t in terms:
        assert type(t) is int and 0<=t<256
        variable=frozenset(i for i in range(8) if t&(1<<i))
        assert len(variable)<=degree
        total+=variable.issubset(present)
    return total%2

def ask(tag,p,led,snapshot=None,limit=12000):
    log=[]
    out=[]
    stop=False
    assert led.charge(tag,"packet_bytes",len(iso.encoded(p)),limit)
    def handle(e):
        nonlocal stop
        assert not stop
        if e["op"]=="permit_fit":
            n=e["upper"]
            assert type(n) is int and n>0
            previous=sum(q["charged"] for q in led.events if q["task"]==tag)
            ans={"ok":previous+n<=limit and led.spent+n<=led.cap}
            stop=not ans["ok"]
        elif e["op"]=="charge":
            assert e["kind"] in UNITS and type(e["n"]) is int and e["n"]>0
            ok=led.charge(tag,e["kind"],e["n"]+1,limit)
            ans={"ok":ok}
            stop=not ok
        else:
            assert e["op"]=="submit"
            out.append(e["out"])
            stop=True
            ans=None
        log.append([e,ans])
        return ans
    iso.child(p,handle,snapshot)
    assert stop
    return {"public":p,"trace":log,"submission":out[0] if out else None}

def run_world(seed):
    rng=random.Random(seed)
    slopes=rng.sample(range(1,256),2)
    bias=[rng.randrange(2) for _ in range(2)]
    c=[rng.randrange(2) for _ in range(3)]
    src=[0]+[1<<i for i in range(8)]
    remainder=[x for x in range(256) if x not in src]
    rng.shuffle(remainder)
    src+=remainder[:16]
    source=[[x,latent(x,slopes,bias)] for x in src]
    led=iso.Ledger(5000)
    assert led.charge("source","annotation_calls",2*len(source),5000)
    source_trace=ask("source",{"mode":"source","source_raw":source},led)
    learned=source_trace["submission"]["stage1"]
    assert all([eval_terms(p,x,1) for p in learned]==latent(x,slopes,bias) for x in range(256))
    encoded=iso.encoded(learned)
    assert led.charge("source","freeze_bytes",len(encoded),5000)
    world={"seed":seed,"truth":{"slopes":slopes,"bias":bias,"mix_bits":c},
           "source_raw":source,"source_trace":source_trace,"source_terms":learned,"source_cost":led.spent,"source_ledger":led.events,
           "source_hash":hashlib.sha256(encoded).hexdigest(),"records":[],"accounts":{}}
    ds=remainder[16:]
    packet={}
    for tag,count in (("mix",14),("thin",2),("shift",80)):
        packet[tag]=[[x,downstream(x,c,slopes,bias,tag=="shift")] for x in ds[:count]]
    with tempfile.TemporaryDirectory() as temp:
        snap=Path(temp)/"snapshot"
        snap.write_bytes(encoded)
        for mode in ARMS:
            m=iso.Ledger(CAP)
            assert m.charge("source","shared_actual_acquisition",led.spent,CAP)
            for tag,raw in packet.items():
                assert m.charge(tag,"annotation_calls",len(raw),12000)
                p={"mode":mode,"source_raw":source,"stage2_raw":raw}
                r=ask(tag,p,m,snap if mode in ("retain","hybrid") else None)
                world["records"].append({"tag":tag,"arm":mode,**r})
            world["accounts"][mode]={"cost":m.spent,"events":m.events}
        assert snap.read_bytes()==encoded
    return world

def grade(w):
    s,b,c=[w["truth"][k] for k in ("slopes","bias","mix_bits")]
    for row in w["records"]:
        e=row["submission"]
        tag=row["tag"]
        seen={x for x,_ in row["public"]["stage2_raw"]}
        n=0
        bad=0
        if e and e["terms"] is not None:
            # New compiled expression is scored with no source callable.
            for x in range(256):
                if x in seen: continue
                n+=1
                bad+=eval_terms(e["terms"],x,2)!=downstream(x,c,s,b,tag=="shift")
            status="valid" if bad==0 else "wrong"
        else:
            status="budget" if e is None else "refused"
        row["verdict"]={"status":status,"evaluated":n,"wrong_points":bad,"opportunities":256-len(seen)}
    table={(e["arm"],e["tag"]):e for e in w["records"]}
    for k in ("mix","thin","shift"):
        assert table["retain",k]["submission"]==table["rebuild",k]["submission"]
    assert all(table[a,"thin"]["verdict"]["status"]=="refused" for a in ARMS)
    known=next((e for e in w["records"] if e["verdict"]["status"]=="valid"),None)
    assert known
    points=[i for i in range(256) if i not in {x for x,_ in known["public"]["stage2_raw"]}]
    forged=sorted(set(known["submission"]["terms"])^{0})
    assert all(eval_terms(forged,x,2)!=downstream(x,c,s,b,known["tag"]=="shift") for x in points)

def main():
    start=time.monotonic()
    worlds=[run_world(s) for s in SEEDS]
    for w in worlds: grade(w)
    a,b=[resource.getrusage(i) for i in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    print(json.dumps({"worlds":worlds,"physical":{"wall_s":time.monotonic()-start,
          "cpu_s":a.ru_utime+a.ru_stime+b.ru_utime+b.ru_stime,"self_rss_kib":a.ru_maxrss,
          "child_rss_kib":b.ru_maxrss}},sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
