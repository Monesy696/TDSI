"""C02 developmental driver. Nothing in this file is mounted in the solver."""
import hashlib
import itertools
import json
import pathlib
import random
import resource
import sys
import tempfile
import time

HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE

SEEDS=(1201,1202,1203,2201,2202,2203,9901)
ARMS=("demand","indexed","cold")
ALLOWED={"load_bytes","grammar","edge_lookup","edge_visit","lookup","make_view",
         "cache_write","intersection","enumerate","candidate","output"}

def world(seed,zero=False):
    rng=random.Random(seed)
    return {k:[sorted(rng.sample(range(9),2)) if not zero else [] for _ in range(9)]
            for k in ("a","b","c","d")}

def truth(g,spec):
    # Independent finite predicate over every possible witness and output.
    def belongs(path,x,z):
        return any(y in g[path[0]][x] and z in g[path[1]][y] for y in range(9))
    f = spec[0]
    if f=="and":
        return [[z for z in range(9) if all(belongs(p,x,z) for p in spec[1:])] for x in range(9)]
    if f=="path":
        return [[z for z in range(9) if belongs(spec[1],x,z)] for x in range(9)]
    if f=="path-alias":
        return [[z for z in range(9) if any(z in g[spec[2]][y] for y in reversed(g[spec[1]][x]))]
                for x in range(9)]
    raise ValueError(spec)

def ext(g,expr):
    if not (type(expr) is list and 1<=len(expr)<=2 and all(type(p) is list and len(p)==2
            and p[0] in ("a","b") and p[1] in ("c","d") for p in expr)):
        return None
    return truth(g,["and",*expr])

def attempt(ident, g, spec, mode, xs, ledger, snap=None, limit=1400):
    expected=truth(g,spec)
    packet={"mode":mode,"graph":g,"obs":[[x,expected[x]] for x in xs]}
    log=[]
    sub=None
    accepted=None
    terminal=None
    queried=0
    def charge(kind,n):
        nonlocal terminal
        allowed=ledger.charge(ident,kind,n,limit)
        if not allowed:
            terminal="budget"
        return allowed
    assert charge("packet",len(iso.encoded(packet)))
    def handle(msg):
        nonlocal sub,accepted,terminal,queried
        assert terminal is None
        log.append(msg)
        if not charge("protocol_message",1):
            return {"ok":False}
        op=msg["op"]
        if op=="debit":
            assert msg["kind"] in ALLOWED and type(msg["n"]) is int and msg["n"]>0
            return {"ok":charge(msg["kind"],msg["n"])}
        if op=="query":
            if mode not in ("teacher","interactive"):
                terminal="forbidden"
                return None
            queried+=1
            if queried>(1 if mode=="interactive" else 4) or not charge("teacher_checks",81):
                terminal="budget"
                return {"accepted":False}
            accepted_now=ext(g,msg["expr"])==expected
            if accepted_now:
                accepted={"expr":msg["expr"],"trace":iso.sha(log)}
                terminal="accepted"
            return {"accepted":accepted_now}
        if op=="identity":
            assert snap and msg["sha"]==hashlib.sha256(snap.read_bytes()).hexdigest()
        elif op=="submit":
            sub=msg
            terminal="submitted"
        elif op=="abstain":
            terminal="abstain"
        else:
            raise AssertionError(msg)
    iso.child(packet,handle,snap)
    assert terminal is not None
    return {"id":ident,"public":packet,"events":log,"terminal":terminal,"accepted":accepted,"submission":sub,
            "hidden_spec":spec}

def score(row):
    s=row["submission"]
    actual=truth(row["public"]["graph"],row["hidden_spec"])
    if s is None:
        return row["terminal"],0
    return ("valid" if ext(row["public"]["graph"],s["expr"])==actual==s["rows"] else "wrong"),81

def run():
    sources=[(1201,["path",["a","c"]]),(1202,["path",["b","d"]]),
             (1201,["path-alias","a","c"])]
    teacher=iso.Ledger(5000)
    training=[attempt("T"+str(i),world(seed),spec,"teacher",range(5),teacher)
              for i,(seed,spec) in enumerate(sources)]
    assert all(r["accepted"] for r in training)
    assert training[0]["events"]==training[2]["events"]
    assert training[0]["accepted"]==training[2]["accepted"]
    assert training[0]["accepted"]["expr"]!=training[1]["accepted"]["expr"]
    # A learner-selected two-step path, not the target formula from the generator.
    catalog=[{"path":r["accepted"]["expr"][0],"source":r["id"],"trace":r["accepted"]["trace"]}
             for r in training[:2]]
    acquire=iso.Ledger(4200)
    for event in teacher.events:
        if event["task"]!="T2" and event["charged"]:
            assert acquire.charge("prepare",event["kind"],event["charged"],4200)
    assert acquire.charge("prepare","persist_snapshot_bytes",len(iso.encoded(catalog)),4200)
    interactive=iso.Ledger(1800)
    limited=attempt("I0",world(1203),["path",["b","d"]],"interactive",range(4),interactive)
    assert limited["terminal"]=="accepted" and sum(m["op"]=="query" for m in limited["events"])==1
    budget_test=iso.Ledger(3000)
    p=attempt("S0",world(1201),["path",["a","c"]],"teacher",range(1),budget_test)
    budget_test.cap=budget_test.spent+len(iso.encoded({"mode":"cold","graph":world(2201),"obs":[]}))+2
    cap_event=attempt("S1",world(2201),["path",["a","c"]],"cold",[],budget_test)
    assert p["accepted"] and cap_event["terminal"]=="budget" and not cap_event["submission"]
    assert not budget_test.events[-1]["allowed"]
    rows=[]
    ledgers={}
    with tempfile.TemporaryDirectory() as tmp:
        snap=pathlib.Path(tmp)/"freeze.json"
        snap.write_bytes(iso.encoded(catalog))
        hid=pathlib.Path(tmp)/"outside"
        hid.write_text("REFERENCE CONTROL")
        probe=[]
        paths=[str(hid),str(HERE/"controller.py"),"/snapshot.json"]
        iso.child({"mode":"probe","paths":paths},probe.append,snap)
        assert probe==[{"op":"probe","result":{paths[0]:2,paths[1]:2,paths[2]:0,"write":30,"socket":1}}]
        digest=hashlib.sha256(snap.read_bytes()).hexdigest()
        for arm in ARMS:
            led=iso.Ledger(14000)
            if arm!="cold":
                assert led.charge("acquisition","actual_common_acquisition",acquire.spent,14000)
            for j,seed in enumerate(SEEDS[3:]):
                g=world(seed,seed==9901)
                spec=["and",["a","c"],["b","d"]] if j!=1 else ["and",["a","c"],["b","c"]]
                xs=range(6) if j%2==0 else range(3)
                rows.append(attempt("B"+str(j),g,spec,arm,xs,led,snap if arm!="cold" else None))
            ledgers[arm]={"events":led.events,"total":led.spent}
        assert digest==hashlib.sha256(snap.read_bytes()).hexdigest()
    # Terminal validation starts only after all learner processes terminated.
    verdicts=[score(row) for row in rows]
    assert ext(rows[0]["public"]["graph"],[["a","b"]]) is None
    wrong_probe={**rows[0],"submission":{"expr":[["a","c"]],"rows":[[]]*9}}
    assert score(wrong_probe)[0]=="wrong"
    assert all(r["terminal"]=="abstain" for r in rows if r["id"]=="B3")
    return {"sources":training,"trainer":teacher.events,"acquisition":acquire.events,
            "limited":limited,"interactive":interactive.events,"budget_test":budget_test.events,
            "cap_outcome":cap_event,"snapshot":catalog,"digest":digest,
            "rows":rows,"external":verdicts,"accounts":ledgers}

if __name__=="__main__":
    start=time.monotonic()
    data=run()
    a,b=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    data["physical"]={"wall":time.monotonic()-start,"parent_cpu_s":a.ru_utime+a.ru_stime,
       "child_cpu_s":b.ru_utime+b.ru_stime,"parent_rss_kib":a.ru_maxrss,"child_rss_kib":b.ru_maxrss}
    print(json.dumps(data,sort_keys=True,separators=(",", ":")))
