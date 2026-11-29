"""C01 independent truth interpreter and fixed-family developmental diagnostic."""
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as isolation
isolation.HERE=HERE

def expected(form):
    arr=list(range(5))
    for name,k in form:
        if name=="plus": arr=[(i+k)%5 for i in arr]
        elif name=="constant": arr=[k]*5
        else: raise ValueError(name)
    return arr

# An extensional evaluator with literal transition tables, not the learner evaluator.
def verdict(program, truth):
    if program is None:
        return None,0
    assert type(program) is list and len(program)<=2 and all(x in "CID" and len(x)==1 for x in program)
    tables={"C":[2,2,2,2,2],"I":[1,2,3,4,0],"D":[0,2,4,1,3]}
    for i,target in enumerate(truth):
        v=i
        for op in program:
            v=tables[op][v]
        if v!=target:
            return False,i+1
    return True,5

def solve(opaque,mode,arr,observed,budget,snap=None):
    events=[]
    submitted=None
    ended=False
    status="budget"
    remaining=budget
    terminal_cost=0
    packet={"mode":mode,"observations":[[x,arr[x]] for x in observed]}
    def handle(msg):
        nonlocal remaining,submitted,ended,status,terminal_cost
        assert not ended
        if msg["op"]=="debit":
            assert msg["kind"] in ("candidate","primitive")
            allowed=remaining>0
            if allowed:remaining-=1
            events.append({"message":msg,"charged":int(allowed)})
            if not allowed:ended=True
            return {"ok":allowed}
        if msg["op"]=="verify" and mode=="teacher":
            assert remaining>=5
            good,count=verdict(msg["program"],arr)
            remaining-=count
            terminal_cost+=count
            events.append({"message":msg,"actual_points":count,"passed":good})
            if good:submitted=msg; ended=True; status="accepted"
            return {"passed":good}
        if msg["op"]=="submit" and mode!="teacher":
            submitted=msg; ended=True; status="submitted"
        elif msg["op"]=="abstain":
            ended=True; status="abstain"
        else:raise AssertionError(msg)
        events.append({"message":msg})
    isolation.child(packet,handle,snap)
    assert ended
    return {"id":opaque,"packet":packet,"status":status,"submitted":submitted,
            "events":events,"meter":budget-remaining,"teacher_points":terminal_cost}

def execute():
    # Neither source generator formula is in the mounted learner input.
    sources=[(("plus",2),),(("plus",1),("plus",1))]
    train=[solve(f"S{i}","teacher",expected(form),[0,1,3],90) for i,form in enumerate(sources)]
    assert all(r["status"]=="accepted" for r in train)
    assert train[0]["submitted"]==train[1]["submitted"]
    assert train[0]["submitted"]["program"]==["I","I"]
    snapbody={"program":train[0]["submitted"]["program"],"source_ids":[r["id"] for r in train],
        "trace_sha":isolation.sha([r["events"] for r in train])}
    tasks=[
        ("Q7",[("plus",2)],[0]),("Q2",[("constant",2)],[0]),
        ("Q4",[("plus",2)],[0,1,3]),("Q9",[("constant",2)],[0,1,3])]
    counters={}
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        snap=Path(tmp)/"frozen.json"
        snap.write_bytes(isolation.encoded(snapbody))
        before=hashlib.sha256(snap.read_bytes()).hexdigest()
        for mode in ("named-first","inline-first","inline-late","flat","guard"):
            # Acquisition split out but reserved in all exact-slot conditions, to avoid
            # treating preparation as free. Count rows cumulatively without reset.
            common=sum(r["meter"] for r in train)
            acquisition=common if mode!="flat" else 0
            cap=620
            spent=acquisition
            for ident,form,obs in tasks:
                row=solve(ident,mode,expected(form),obs,min(120,cap-spent),snap)
                spent+=row["meter"]
                row.update(mode=mode,cumulative=spent)
                records.append(row)
            counters[mode]={"acquisition":acquisition,"learner_total":spent,"cap":cap}
        after=hashlib.sha256(snap.read_bytes()).hexdigest()
    assert before==after
    # No learner process or feedback route remains alive when target scoring begins.
    tables={ident:expected(form) for ident,form,_ in tasks}
    scored=[]
    for r in records:
        sub=r["submitted"]
        score,visited=verdict(sub["program"] if sub else None,tables[r["id"]])
        scored.append({"id":r["id"],"mode":r["mode"],"correct":score,"external_points":visited})
    return {"training":train,"snapshot":snapbody,"before":before,"after":after,
            "rows":records,"verdicts":scored,"accounts":counters,
            "lifecycle_note":"Acquisition, candidate and primitive/teacher points only; OS, storage and final external evaluation are separate."}

if __name__=="__main__":
    start=time.monotonic()
    r=execute()
    r["physical"]={"elapsed_s":time.monotonic()-start,"controller_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "child_rss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
    print(json.dumps(r,ensure_ascii=False,separators=(",",":")))
