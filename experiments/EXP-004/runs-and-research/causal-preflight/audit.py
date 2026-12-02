"""Independent audit of public runs; never imports policy, service, or grader."""
import gzip,hashlib,json,sys,time
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
def h(s):
    return hashlib.sha256(json.dumps(s,separators=(",",":"),sort_keys=True).encode()).hexdigest()
def read(p): return json.loads(p.read_text())
def rows(p): return [json.loads(x) for x in p.read_text().splitlines()]
root=Path(sys.argv[1]); source=Path(sys.argv[2]); start=time.process_time_ns()
family=read(root/"state.json")["family"]
ed=set()
with gzip.open(source,"rt") as f:
    for l in f:
        if l.startswith("#") or not l.strip(): continue
        a,b=map(int,l.split()); ed.add((a,b))
        if family=="grqc": ed.add((b,a))
def check(p):
    return p is not None and all((a,b) in ed for a,b in zip(p,p[1:]))
def eval_row(x):
    a,d,p=x
    return "reject" if p is None else "pass" if p[0]==a and p[-1]==d and len(p)==3 and check(p) else "wrong"
grades=read(root/"grades.json")
metrics=defaultdict(Counter); modes=defaultdict(dict); spent=0
raw_source={}
for k,res in zip(grades["order"],grades["received"],strict=True):
    r=read(root/(k+".json")); mode=r["mode"]; arm=r["arm"]
    w=read(root/(mode+".source.json")); q=w["spec"]
    if mode not in raw_source:
        source_rows=rows(root/(mode+".source.debits.jsonl"))
        assert all(v==check(q["triples"][cert]["prefix"]+[dst])
                   for epoch,cost,cert,dst,v in source_rows)
        raw_source[mode]=sum(x[1] for x in source_rows)
        spent+=raw_source[mode]
    assert h(w["bits"])==r["snapshot"]
    for name,z in q["triples"].items():
        used=set(z["history"]+[z["review"]]+z["train"])
        assert not used.intersection(z["hold"]+z["oldhold"])
        assert len(used)==len(z["history"])+1+20
    rec=root/(k+".debits.jsonl")
    assert h(rec.read_text())==r["tx_sha"]
    tx=rows(rec); pay=Counter()
    for stage,cost,action in tx:
        pay[stage]+=cost
        assert (stage,cost)==((0,1) if action.startswith("review:") else
                              (1,2) if action.startswith("suffix:") else (2,1))
    assert [pay[i] for i in range(3)]==r["spend"]
    assert pay[0]<=1 and pay[1]<=3 and pay[2]<=21 and sum(pay.values())<=25
    spent+=sum(pay.values())
    trace=r["trace"]; audit=next(x for x in trace if x[0]=="review")
    _,rev,path,v,bits,after=audit
    assert v==check(path) and bits==w["bits"][rev]+[v]
    assert after[rev]==(sum(bits)*20>=17*len(bits))
    active=r["final_cert"]
    expected={x for x in q["events"] if x not in q["stale"] and all(active[d] for d in q["deps"][x])}
    assert expected==set(r["menu"])
    if family=="grqc":
        persisted=read(root/(k+".early.json"))
        restores=[x for x in trace if x[0]=="restore_early_receipt"]
        assert len(restores)==1 and restores[0][1]==h(persisted)
        assert persisted["source"]==r["snapshot"] and 0<r["bytes"]<=4096
    if r["select"]:
        c=next(x for x in trace if x[0]=="receipt")[1]
        assert c[0]==r["select"] and all(active[a] and ver==1 for a,ver in c[3])
        assert any(e[0]=="actual_prior_call" and check(e[-1]) for e in trace)
        full=next(x for x in trace if x[0]=="independent_full_path")
        assert len(full[2])==20 and all(v==check(path) for dst,path,v in full[2])
        assert sum(v for _,_,v in full[2])>=17 and r["cap"][0]==r["select"]
    assert res==list(map(eval_row,r["submits"]))
    keep={n for n,ii in r["groups"].items() if all(res[i]=="pass" for i in ii)}
    old=len(keep&{"A","B"}); new=len(keep-{"A","B"})
    net=new+old-2
    metrics[arm].update(r["work"])
    metrics[arm].update(dict(worlds=1,obs=sum(pay.values()),source_share=raw_source[mode],
                             cpu_ns=r["cpu_ns"],old_kept=old,new=new,net=net,
                             duplicate=sum(x[0]=="duplicate_notice" for x in trace),
                             version_revoked=sum(x[0]=="revoked" for x in trace),
                             budget_refused=sum(x[0]=="budget_reject" for x in trace),
                             terminal_pass=res.count("pass"),terminal_wrong=res.count("wrong"),
                             terminal_reject=res.count("reject")))
    metrics[arm]["peak_bytes"]=max(metrics[arm]["peak_bytes"],r["bytes"])
    modes[mode][arm]=dict(rank=r["ranks"],review=rev,review_pass=v,cert=after,menu=r["menu"],
                           choice=r["select"],hold=sorted(keep),net=net,obs=sum(pay.values()))
assert read(root/"state.json")["spent"]==spent
counts=Counter()
for mode,vals in modes.items():
    e,w=vals["E0"],vals["W0"]
    counts["split_review"]+=e["review"]!=w["review"]
    counts["split_certificate"]+=e["cert"]!=w["cert"]
    counts["split_menu"]+=e["menu"]!=w["menu"]
    counts["split_hold"]+=e["hold"]!=w["hold"]
    counts["lau_same_actions"]+= all(all(vals[a][k]==vals[b][k] for k in ["review","menu","choice","hold","net"])
                                     for a,b in [("E0","E1"),("W0","W1")])
    d=vals["W1"]["net"]-vals["ADAPT"]["net"]
    counts["W1_vs_ADAPT_"+("win" if d>0 else "loss" if d<0 else "tie")]+=1
exact=read(root/"exact.json")
print(json.dumps(dict(counts=counts,actual_debits=spent,source_unique=sum(raw_source.values()),
                      exact_models=len(exact),exact_visited=sum(x[-1] for x in exact),
                      modes=modes,by_arm=metrics,audit_cpu_ns=time.process_time_ns()-start),ensure_ascii=False,indent=2))
