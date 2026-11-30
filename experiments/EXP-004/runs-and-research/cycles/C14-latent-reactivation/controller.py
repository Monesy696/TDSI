import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
ARMS=("dependency","sorted","periodic","disabled")
IPC=dict(processes=0,to_child=0,from_child=0)


def enc(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def meta(raw):
    return dict(size=len(raw),sha=hashlib.sha256(raw).hexdigest())


def save(f,o):
    raw=enc(o)
    f.write_bytes(raw)
    return meta(raw)


def one(data,path=None):
    out=[]
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(data))+1
    def consume(msg):
        IPC["from_child"]+=len(enc(msg))+1
        out.append(msg)
    iso.child(data,consume,path)
    assert len(out)==1
    return out[0]


def oracle(x,p,b):
    bits=[int(t) for t in f"{x:03b}"[::-1]]
    y=int("".join(str(bits[j]) for j in p)[::-1],2)
    return y^b


def fixture():
    return [
      ("early","A",(1,0,2),6,False),
      ("late","D",(2,0,1),3,False),
      ("mismatch","Z",(1,2,0),5,False),
      ("ambiguous","B",(0,2,1),1,True),
    ]


def rows_for():
    return [dict(id=k,type="ABCD"[k//6],source_version=(2 if k%6<4 else 1),
                 code=(3,5,6,7,3,5)[k%6]) for k in range(24)]


def learn(kind,p,b,ambiguous,scope):
    full=[oracle(x,p,b) for x in range(8)]
    examples=[[x,full[x]] for x in ((0,1) if ambiguous else (0,1,2,4))]
    result=one(dict(phase="learn",examples=examples))
    candidate=result["program"]
    certificate=None; validations=0
    if candidate is not None:
        axes,k=candidate
        if sorted(axes)==[0,1,2] and 0<=k<8:
            validations=8
            if [oracle(x,axes,k) for x in range(8)]==full:
                certificate=dict(program=candidate,scope=scope,type=kind,source_version=2)
    return dict(examples=examples,result=result,truth=full,certificate=certificate,validated=validations)


def score(answers,calls,records,cert,true,active):
    marks=[]
    for (scope,epoch,item),answer in zip(calls,answers,strict=True):
        if answer is None:
            marks.append("refuse")
        elif answer=="denied":
            marks.append("denied")
        else:
            r=records.get(item)
            good=(epoch==1 and cert is not None and r is not None and item in active and
                  scope==cert["scope"] and r["type"]==cert["type"] and
                  r["source_version"]==cert["source_version"] and
                  answer==[item,r["source_version"],true[r["code"]]])
            marks.append("exact" if good else "wrong")
    return marks


def terminal(folder,node,records,truth):
    epoch=node["epoch"]; scope=node["scope"]
    dest=folder/f"app-{epoch}.json"
    m=save(dest,node)
    calls=[[scope,epoch,i] for i in range(32)]
    calls.extend([[scope,epoch-1,0],["valid-other-scope",epoch,0]])
    out=one(dict(phase="apply",calls=calls,sha=m["sha"]),dest)
    assert out["outputs"][-2:]==["denied","denied"]
    assert out["read_bytes"]==m["size"] and meta(dest.read_bytes())==m
    marks=score(out["outputs"],calls,records,node["certificate"],truth,
               {r["id"] for r in node["active"]})
    assert len(marks)==34
    if epoch==0:
        assert marks[:-2]==["refuse"]*32
    return dict(meta=m,calls=calls,output=out,marks=marks)


def run():
    t=time.monotonic()
    worlds={}
    for name,kind,p,b,ambiguous in fixture():
        scope="C14-"+name
        rows=rows_for()
        records={r["id"]:r for r in rows}
        orig=dict(scope=scope,epoch=0,certificate=None,active=[])
        arms={}
        with tempfile.TemporaryDirectory(prefix="c14-") as d:
            for arm in ARMS:
                folder=Path(d)/arm
                folder.mkdir()
                a=one(dict(phase="archive",rows=rows,arm=arm,scope=scope))
                assert a["node"]["rows"]==rows and a["node"]["scope"]==scope
                if a["node"]["index"] is not None:
                    if arm=="dependency":
                        recovered={(k,i) for k,ids in a["node"]["index"].items() for i in ids}
                    else:
                        recovered={tuple(row) for row in a["node"]["index"]}
                    assert recovered=={(f'{r["type"]}:{r["source_version"]}',i) for i,r in enumerate(rows)}
                info=save(folder/"archive.json",a["node"])
                arms[arm]=dict(initial=a,archive=info,terminals=[terminal(folder,orig,records,None)])
            fit=learn(kind,p,b,ambiguous,scope)
            cert=fit["certificate"]
            for arm,x in arms.items():
                folder=Path(d)/arm
                arch=folder/"archive.json"
                assert meta(arch.read_bytes())==x["archive"]
                resumed=one(dict(phase="promote",sha=x["archive"]["sha"],certificate=cert),arch)
                assert resumed["node"]["certificate"]==cert and resumed["read_bytes"]==x["archive"]["size"]
                assert len(resumed["inspected"])<=6
                assert resumed["node"]["scope"]==scope and resumed["node"]["epoch"]==1
                assert resumed["node"]["active"]==[records[i] for i,f,s in resumed["inspected"] if f and s]
                x.update(resumed=resumed)
                x["terminals"].append(terminal(folder,resumed["node"],records,fit["truth"]))
        worlds[name]=dict(kind=kind,scope=scope,rows=rows,fit=fit,arms=arms)
    assert IPC["processes"]==68
    r,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=worlds,ipc=IPC,physical=dict(wall_s=time.monotonic()-t,
      cpu_s=r.ru_utime+r.ru_stime+c.ru_utime+c.ru_stime,rss_kib=r.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
