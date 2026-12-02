"""Frozen source roster, authored construct controls, independent output scorer."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil,subprocess,sys,tempfile,types
from pilot import HERE,W00,digest

PIN="0e67da6af879e4bad3d7cd3c196e8d551b445725"
GROUPS=("InsideOutside","FilledNotFilled","HorizontalVertical")

def fixtures():
    closed=[[0,0,0,0,0],[0,1,1,1,0],[0,1,0,1,0],[0,1,1,1,0],[0,0,0,0,0]]
    opened=[[0,0,0,0,0],[0,1,0,1,0],[0,1,0,1,0],[0,1,1,1,0],[0,0,0,0,0]]
    small=[[1,1,1],[1,0,1],[1,1,1]]
    shift=[[0,0,0,0],[1,1,1,0],[1,0,1,0],[1,1,1,0]]
    def setcell(x,r,c):
        q=[z[:] for z in x]; q[r][c]=2
        return q
    cp={"input":closed,"output":setcell(closed,2,2)}
    op={"input":opened,"output":opened}
    sp={"input":small,"output":setcell(small,1,1)}
    return {"fixture-positive":{"train":[cp,op,sp],"test":[{"input":shift,"output":setcell(shift,2,1)}]},
            "fixture-ambiguous":{"train":[cp,sp],"test":[{"input":opened,"output":opened}]}}

def run(root):
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==PIN
    cases=[]
    for group in GROUPS:
        paths=sorted((root/"corpus"/group).glob("*.json"))
        assert len(paths)==10
        for p in paths:
            data=p.read_bytes()
            cases.append((group+"/"+p.stem, group, json.loads(data),sha256(data).hexdigest()))
    for name,task in fixtures().items():
        cases.append((name,"fixture",task,digest(task)))
    sys.path.insert(0,str(W00))
    iso=types.ModuleType("p03_iso"); iso.__file__=str(W00/"run.py")
    exec(compile((W00/"run.py").read_bytes(),iso.__file__,"exec"),iso.__dict__)
    result={}
    with tempfile.TemporaryDirectory(prefix="arc-p03-") as tmp:
        iso.HERE=Path(tmp)
        shutil.copyfile(HERE/"relation_grid.py",iso.HERE/"learner.py")
        for key,group,t,sha in cases:
            msg={"demos":t["train"],"inputs":[x["input"] for x in t["test"]]}
            traces={}
            for arm in ("learned","direct","local"):
                log=[]
                def recv(reply):
                    assert reply["op"]=="commit" and not log
                    log.append(reply)
                    return None
                iso.child({**msg,"arm":arm},recv)
                traces[arm],=log
            assert all(traces["learned"][k]==traces["direct"][k] for k in ("prediction","reason","fits"))
            truth=[x["output"] for x in t["test"]]
            outcomes={}
            for arm,x in traces.items():
                p=x["prediction"]
                verdict="refused" if p is None else "exact" if p==truth else "wrong"
                outcomes[arm]=dict(submission=x,score=verdict)
            result[key]=dict(group=group,source_sha=sha,visible_sha=digest(msg),gold_sha=digest(truth),arms=outcomes)
    summary={}
    for group in (*GROUPS,"fixture"):
        summary[group]={arm:dict(Counter(z["arms"][arm]["score"] for z in result.values() if z["group"]==group)) for arm in ("learned","direct","local")}
    gates={"positive_exact":result["fixture-positive"]["arms"]["learned"]["score"]=="exact",
           "ambiguity_refused":result["fixture-ambiguous"]["arms"]["learned"]["submission"]["reason"]=="ambiguity"}
    return dict(source=PIN,controls=gates,summary=summary,raw=result)
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
