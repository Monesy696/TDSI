"""Relational composition, fitted capabilities, transaction and cost recomputation."""
import base64
from collections import Counter
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import sys
from world import CHART, REVISIONS, seeded


def seal(o):
    b=json.dumps(o,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(b).hexdigest(),size=len(b))


def named_ports(facts):
    l={s:h for k,s,h in facts if k==0}; r={h:p for k,h,p in facts if k==1}
    return {x:r[h]-20 for x,h in l.items()}


def grammar(kind):
    keys=range(8)
    if kind=="map":
        x=[[i^b for i in keys] for b in keys]
        y=[[i for i in range(b,8)]+list(range(b)) for b in keys]
        return {tuple(t) for t in x+y},128
    return {tuple((i//(2**b)+d)%2 for i in keys) for b in range(3) for d in range(2)},48


def analyse(a,b):
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    p=Path(__file__).parent.parent/"CL-DEV-001-P0/results/primary.json.gz.b64"
    src=gzip.decompress(base64.b64decode(p.read_bytes()))
    assert hashlib.sha256(src).hexdigest()==a["source_sha"]=="3f1c947a54afbb5ed24eb525f3a928ce58662110fa273c5b0ea9099bf2756af5"
    old=json.loads(src); pos=old["worlds"]["positive"]
    base=a["common"]; ident=seal(pos["ability"])["sha"]
    assert a["origin_object"]==pos["ability"] and a["paid_origin"]==pos["source"]
    assert base==dict(epoch=0,rows=old["facts"],form=pos["fit"]["candidate"],lineage=ident,
                      evidence=[],operators={},rejected=[],materialized=None)
    assert base["form"]==[0,0] and a["ipc"]["processes"]==60
    assert a["routine"]==[[i,j] for i in range(8) for j in range(8)]
    goals=[[g,g+2,u] for g in range(6) for u in range(8)]
    assert a["goals"]==goals
    res={}
    for name,w in a["worlds"].items():
        t={int(g):v for g,v in w["charts"].items()}
        assert seeded(name)==t
        assert w["versions"][0]==base["rows"] and w["authority_row_checks"]==16
        tables=list(map(named_ports,w["versions"])); out={}
        for ep in (1,2):
            oldt,new=tables[ep-1:ep+1]
            assert w["versions"][ep][:8]==base["rows"][:8]
            assert [k for k in new if new[k]!=oldt[k]]==list(REVISIONS[name][ep-1])
            assert all(new[i]==(oldt[i]+ep+1)%8 for i in REVISIONS[name][ep-1])
        for arm,z in w["arms"].items():
            assert z["source"]==seal(base)
            lo=base["rows"]; ix=None; learned={}; rejected=[]; obs=[]
            old_usable=set(); ops=1; credits=0
            costs=Counter(snapshot_writes=z["source"]["size"]); op_breakdown=Counter()
            led=[]; ends=[]
            for ep,rec in enumerate(z["epochs"]):
                st=dict(arm=arm,epoch=ep,rows=lo,materialized=ix,operators=learned,form=base["form"],
                        lineage=ident,rejected=rejected,evidence=obs)
                assert rec["state"]==st and seal(st)==rec["snapshot"]
                assert named_ports(lo)==tables[ep]
                runtime={k:v for k,v in st.items() if k not in ("evidence","rejected")}
                assert seal(runtime)==rec["binding"] and rec["app"]["read_bytes"]==rec["binding"]["size"]
                costs["snapshot_writes"]+=rec["snapshot"]["size"]+rec["binding"]["size"]
                costs["snapshot_reads"]+=rec["app"]["read_bytes"]
                dep=lambda g:CHART[g][1]
                evalval=lambda g,x,u,data:data[g][((tables[ep][x] if dep(g) else x)+u)%8]
                routine=[tables[ep][x]==j for x,j in a["routine"]]
                preds=[evalval(g,x,u,{g:learned[str(g)]["table"]}) if str(g) in learned else None for g,x,u in goals]
                got=rec["app"]
                assert got["core"]==routine and got["pred"]==preds and rec["core"]==["exact"]*64
                marks=["refuse" if v is None else "exact" if v==evalval(*q,t) else "wrong"
                       for q,v in zip(goals,preds,strict=True)]
                assert rec["marks"]==marks
                groups={g for g in t if marks[g*8:(g+1)*8]==["exact"]*8}
                assert len({(CHART[g],tuple(t[g])) for g in groups})==len(groups)
                assert not any(k=="wrong" for k in marks) and old_usable<=groups
                changed=REVISIONS[name][ep-1] if ep else ()
                upper_calls=sum(str(g) in learned and dep(g) for g,_,_ in goals)
                n=64+upper_calls
                billed=dict(lower_call=n,core_contract=64,offer=48)
                billed["ordinary_index_read" if ix is not None else "primitive_row_scan"]=n*(1 if ix is not None else 32)
                if learned: billed["upper_execution"]=8*len(learned)
                assert got["ops"]==billed
                op_breakdown.update(billed)
                ops+=billed["lower_call"]+sum(v for k,v in billed.items() if k!="lower_call")+3+112
                assert ops==rec["op_cumulative"]<=16384
                ends.append(dict(goals=dict(Counter(marks)),usable=sorted(groups),newly=sorted(groups-old_usable),
                       lost=sorted(old_usable-groups),old_stable_exact=64-8*len(changed),old_changed_exact=8*len(changed),
                       dependent_heldout_calls=upper_calls))
                old_usable=groups
                if ep==2: break
                tx=z["transactions"][ep]; vals=tx["records"]; n0=0
                evidence_count=len(obs)
                desc=tx["descriptor"]
                hint=REVISIONS[name][ep]
                want=list(hint if name!="partial" else hint[:1])
                scoped=arm!="full" and name=="sparse"
                assert desc==dict(complete=name!="partial",ids=want)
                requirements=list(hint) if scoped else list(range(8))
                cost_verify=(2 if scoped else 0)+len(requirements)
                bought=12 if arm=="save-only" else 20-cost_verify
                assert [x["req"] for x in vals[:len(requirements)+int(scoped)]]==(
                    ([["proof"]] if scoped else [])+[["verify",i] for i in requirements])
                assert len(vals)==len(requirements)+int(scoped)+bought+1
                byphase=Counter()
                for j,ev in enumerate(vals):
                    req=ev["req"]
                    if req==["over-limit"]:
                        assert j==len(vals)-1 and ev==dict(req=req,requested=100,charged=0,used=n0,cum=credits)
                        continue
                    dx=2 if req==["proof"] else 1
                    n0+=dx;credits+=dx
                    byphase[req[0]]+=dx
                    if req[0]=="proof":
                        vv=dict(old=ep,new=ep+1,complete=True,ids=want)
                    elif req[0]=="verify":
                        vv=dict(version=ep+1,row=w["versions"][ep+1][8+req[1]])
                    else:
                        g,u=divmod(len(obs),8)
                        x=(g+u+ep+1)%2
                        code=(tables[ep+1][x] if dep(g) else x)
                        assert req==["probe",g,x,(u-code)%8]
                        vv=dict(code=u,value=t[g][u])
                        obs.append([g,u,vv["value"]])
                    assert ev==dict(req=req,requested=dx,charged=dx,used=n0,cum=credits,value=vv)
                assert 12<=bought==len(obs)-evidence_count and n0<=20 and credits<=40
                ready={}
                for g,u,value in obs: ready.setdefault(g,[]).append(value)
                work=Counter(lower_update=len(requirements),observation_record=bought)
                if scoped: work["proof_check"]=2
                if arm=="ordinary":
                    if ix is None: work["ordinary_index_build"]=16
                    else: work["ordinary_index_update"]=len(requirements)
                    ix=[tables[ep+1][x] for x in range(8)]
                depn=sum(dep(g) for g,_,_ in obs[evidence_count:])
                if depn:
                    work["lower_call"]=depn
                    work["ordinary_index_read" if ix is not None else "primitive_row_scan"]=depn*(1 if ix is not None else 32)
                seen=[]
                # Do not mutate expected older checkpoint state when deriving the next one.
                learned=dict(learned); rejected=list(rejected)
                for g,extent in ready.items():
                    if len(extent)==8 and str(g) not in learned and g not in rejected:
                        family,dependent=CHART[g]
                        params,k=grammar(family)
                        work["candidate_values_built"]+=k;work["candidate_tests"]+=len(params)
                        okay=tuple(extent) in params
                        seen.append([g,int(okay)])
                        if okay:
                            work["formation"]+=1
                            learned[str(g)]=dict(table=extent,kind=family,dependent=dependent,
                                                  basis=[ident] if dependent else [],observed=8,formed=ep+1)
                        else:
                            work["revoke_candidate"]+=1
                            rejected.append(g)
                lo=w["versions"][ep+1]
                nxt=dict(st,epoch=ep+1,rows=lo,materialized=ix,operators=learned,rejected=rejected,evidence=obs)
                update=tx["update"]
                assert update==dict(state=nxt,targeted=scoped,checked=seen,ops=dict(work),read_bytes=rec["snapshot"]["size"])
                costs["snapshot_reads"]+=update["read_bytes"]
                op_breakdown.update(work)
                ops+=sum(work.values())+1
                assert ops==tx["op_cumulative"]<=16384
                led.append(dict(validation=cost_verify,observations=bought,phase_spent=n0,cumulative=credits,
                                targeted=scoped,dependent_probe_calls=depn,denied=1))
            assert z["credits"]==credits and z["op_total"]==ops
            out[arm]=dict(ledger=led,terminals=ends,credits=credits,logic_units=ops,
                         operation_breakdown=dict(op_breakdown),byte_costs=dict(costs),rejected=rejected)
        assert out["ordinary"]["terminals"]==out["candidate"]["terminals"]
        assert out["ordinary"]["ledger"]==out["candidate"]["ledger"]
        res[name]=out
    return dict(worlds=res,source=seal(base),logical_replay_equal=True,physical=[a["physical"],b["physical"]],
                ipc=a["ipc"],external_confirmation=False)


if __name__=="__main__":
    print(json.dumps(analyse(*(json.load(open(p)) for p in sys.argv[1:])),indent=2,sort_keys=True))
