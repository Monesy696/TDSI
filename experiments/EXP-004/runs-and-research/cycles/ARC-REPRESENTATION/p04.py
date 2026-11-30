"""Example broker exposes one legal labeled input; source terminal stays independent."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess,sys,tempfile,types
from pilot import HERE,W00,digest
from p03 import PIN,GROUPS,fixtures
ARMS=("none","fixed","pair-disagreement","expected-certainty")

def make_controls():
    t=fixtures()["fixture-ambiguous"]
    witness=t["test"][0]
    closed=t["train"][0]
    final=[r+[0] for r in witness["input"]]
    return {"diagnostic":dict(train=t["train"],test=[closed,witness,dict(input=final,output=final)]),
           "inert-menu":dict(train=t["train"],test=[closed,t["train"][1],dict(input=final,output=final)])}

def run(root):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    cases=[]
    for g in GROUPS:
        files=sorted((root/"corpus"/g).glob("*.json"))
        assert len(files)==10
        for p in files:
            blob=p.read_bytes()
            cases.append((g+"/"+p.stem, g, json.loads(blob),sha256(blob).hexdigest()))
    cases.extend((name,"control",obj,digest(obj)) for name,obj in make_controls().items())
    sys.path.insert(0,str(W00))
    iso=types.ModuleType("p04_iso"); iso.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),iso.__file__,"exec"),iso.__dict__)
    out={}
    with tempfile.TemporaryDirectory(prefix="p04-") as tmp:
        iso.HERE=Path(tmp)
        words=(HERE/"relation_grid.py").read_text().split('if __name__=="__main__":')[0]
        (iso.HERE/"learner.py").write_text(words+"\n"+(HERE/"probe_agent.py").read_text())
        for key,g,task,signature in cases:
            assert len(task["test"])==3
            samples=task["test"]
            public={"demos":task["train"],"inputs":[e["input"] for e in samples]}
            armdata={}
            for arm in ARMS:
                trace=[]; paid=[]; submission=[]
                def handle(message):
                    assert not submission
                    if message["op"]=="buy":
                        i=message["index"]
                        assert i in (0,1) and not paid and type(i) is int and arm!="none"
                        paid.append(i)
                        answer=samples[i]["output"]
                        trace.append(dict(index=i,receipt_sha=digest(answer),debit=1))
                        return {"label":answer}
                    assert message["op"]=="commit"
                    submission.append(message)
                    return None
                iso.child({**public,"arm":arm},handle)
                accepted,=submission
                assert (paid[0] if paid else None)==accepted["selected"]
                armdata[arm]=dict(cost=len(paid),receipts=trace,submission=accepted)
            terminal=samples[2]["output"]
            for data in armdata.values():
                pred=data["submission"]["prediction"]
                data["score"]="refuse" if pred is None else "exact" if pred==terminal else "wrong"
            out[key]=dict(group=g,file_sha=signature,visible_sha=digest(public),terminal_sha=digest(terminal),arms=armdata)
    totals={}
    for g in (*GROUPS,"control","all-real"):
        sub=[r for r in out.values() if (g=="all-real" and r["group"]!="control") or g==r["group"]]
        totals[g]={a:dict(scores=Counter(r["arms"][a]["score"] for r in sub),cost=sum(r["arms"][a]["cost"] for r in sub)) for a in ARMS}
    control=dict(diagnostic_exact=all(out["diagnostic"]["arms"][a]["score"]=="exact" for a in ARMS[2:]),
         diagnostic_budget_saving_none=out["diagnostic"]["arms"]["none"]["score"]=="refuse",
         cannot_split=all(out["inert-menu"]["arms"][a]["score"]=="refuse" and not out["inert-menu"]["arms"][a]["cost"] for a in ARMS[2:]))
    return dict(source=PIN,totals=totals,controls=control,raw=out)
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
