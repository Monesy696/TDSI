"""Independently re-evaluate the fixed truth, calls and debit sequence."""
from collections import Counter
import hashlib
import itertools
import json
import sys


def seal(o):
    b=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(b).hexdigest(),size=len(b))


def analyse(a,b):
    eq=lambda z:{k:v for k,v in z.items() if k!="physical"}
    assert eq(a)==eq(b)
    rows=a["facts"]
    assert len(rows)==16 and len(set(map(tuple,rows)))==16
    left={u:v for k,u,v in rows if k==0}; right={u:v for k,u,v in rows if k==1}
    composed={u:right[v] for u,v in left.items()}
    base=dict(edges=rows,version=1,dependency=seal(rows)["sha"])
    src=seal(base)
    assert a["teacher"]==[[0,21],[1,21]]
    done=a["goals"]
    assert done==[q for i in range(2,6) for q in [[i,composed[i]],[i,20+(composed[i]-19)%8]]]
    truth=lambda q: composed.get(q[0])==q[1]
    truthv=list(map(truth,done))
    training=[[*q,truth(q)] for q in a["teacher"]]
    shared=[("source","observe",q) for q in rows]+[("source","save",src["sha"])]
    out={}
    for name,x in a["worlds"].items():
        assert x["source"]==src
        assert x["observation"]==training
        costs=list(shared)+[("fit","restore",src["sha"])]+[("fit","teacher",q) for q in a["teacher"]]
        traces=[]
        for i,j in itertools.product((0,1),repeat=2):
            form=[i,j]
            # These two directed maps have disjoint typed namespaces when reversed.
            evid=[[u,v,(i,j)==(0,0) and truth((u,v)),label] for u,v,label in training]
            traces.append(dict(form=form,evidence=evid,fit=all(m==n for _,_,m,n in evid)))
            costs.append(("fit","search",form))
            for u,v,_ in training:
                costs.extend((("fit","estimate",[form,u,v]),("fit","validate",[form,u,v])))
        assert x["fit"]==dict(candidate=[0,0],probe="ENOENT",traces=traces,read_bytes=src["size"])
        good=x["ability"]
        assert good==dict(interface="relation-membership-v1",domain=dict(source_type="x",target_type="y"),version=1,
                          dependency=base["dependency"],contract="typed-directed-exists",
                          source=src["sha"],form=[0,0],evidence=seal(training)["sha"],
                          formation=seal(traces)["sha"],counterexample=traces[1])
        token=seal(dict(edges=rows,ability=good))
        assert x["good"]==token
        costs.extend((("fit","form",[0,0]),("fit","save",token["sha"]),("release","maintenance",base["dependency"])))
        guard={"wrong-origin":"source","wrong-version":"version","wrong-dependency":"dependency"}.get(name)
        assert len(x["attempts"])==(2 if guard else 1)
        for i,r in enumerate(x["attempts"]):
            obj=dict(good)
            if i==0 and guard:
                obj[guard]={"source":"0"*64,"version":2,"dependency":"1"*64}[guard]
            if name=="wrong-candidate":
                obj["form"]=[0,1]
            assert r["manifest"]==obj and r["bound"]==seal(dict(edges=rows,ability=obj))
            costs.extend((("release","restore",r["bound"]["sha"]),("release","validate",r["bound"]["sha"])))
            if i==0 and guard:
                assert r["guard"]==guard and r["restored"]==token and "application" not in r
                costs.extend((("release","fail",guard),("release","revoke",r["bound"]["sha"]),
                              ("release","rollback",token["sha"])))
                continue
            app=r["application"]
            assert r["guard"] is None and app["feedback"]=="denied" and app["offsite"]=="ENOENT"
            assert app["read_bytes"]==r["bound"]["size"]
            costs.append(("apply","feedback-denial","correctness"))
            if name=="budget":
                assert app["status"]=="budget" and app["partial"]==truthv[:1] and r["truth"] is None
                marks=["refuse"]*8
                costs.extend((("apply","execute",done[0]),("apply","execute",done[1]),("apply","fail","budget-stop")))
            else:
                costs.extend(("apply","execute",z) for z in done)
                costs.extend(("judge","terminal",z) for z in done)
                expected=[False]*8 if name=="wrong-candidate" else truthv
                assert app["status"]=="issued" and app["values"]==expected and r["truth"]==truthv
                assert r["forced_calibration"]==(name=="wrong-candidate")
                marks=["exact" if v==w else "wrong" for v,w in zip(expected,truthv,strict=True)]
                if name=="wrong-candidate":
                    costs.append(("judge","fail","negative-candidate"))
            assert r["marks"]==marks
        log=x["ledger"]
        assert log[:17]==a["shared"]
        assert [(r["stage"],r["kind"],r["detail"]) for r in log]==costs
        cap=x["cap"]
        assert cap==(47 if name=="budget" else 112)
        tot=0; layers=Counter(); failures=Counter(); bytes_written=src["size"]+token["size"]; bytes_read=src["size"]
        for r in x["attempts"]:
            bytes_written+=r["bound"]["size"]
            if r["guard"]:
                bytes_written+=r["restored"]["size"]
            else:
                bytes_read+=r["application"]["read_bytes"]
        for r in log:
            ok=tot<cap
            tot+=int(ok)
            assert r["requested"]==1 and r["granted"]==int(ok) and r["after"]==tot<=cap
            (layers if ok else failures)[r["kind"]]+=1
        assert not failures if name!="budget" else (tot==47 and failures=={"execute":1,"fail":1})
        out[name]=dict(evaluation=dict(Counter(marks)),guard=guard,units=tot,granted=dict(layers),
                       denied=dict(failures),isolated_read_bytes=bytes_read,snapshot_write_bytes_with_shared=bytes_written)
    assert a["ipc"]["processes"]==12 and len(out)==6
    assert out["wrong-candidate"]["evaluation"]=={"wrong":4,"exact":4}
    return dict(worlds=out,same_source_snapshot=src,physical=[a["physical"],b["physical"]],
                ipc=a["ipc"],externally_confirmed=False,full_historical_RA_revalidation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(f)) for f in sys.argv[1:])),indent=2,sort_keys=True))
