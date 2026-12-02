from collections import Counter
from datetime import datetime,timezone
import json, os, resource, subprocess, sys, time
from pathlib import Path
from graph import build,load,digest,packed
from plan import ARMS, visible, decide_buy, joint, order_station, calibration
from service import Authority,tscore

def now(): return datetime.now(timezone.utc).isoformat()
def write(p,record):
    q=p.with_suffix(p.suffix+".next")
    q.write_bytes(packed(record)+b"\n")
    os.replace(q,p)

def worker(spec, graph, source, arm, book, early=None):
    start=time.process_time_ns()
    work=Counter()
    au=Authority(spec,graph,book)
    au.bits={k:list(v) for k,v in source.items()}
    au.cert={k:True for k in source}
    # Public policy input, not the private audit probes or holdout.
    pub={k:spec[k] for k in ("deps","events","pri","stale","revoke")}
    store={k:tuple(q["prefix"]) for k,q in sorted(spec["triples"].items())}
    if early is not None:
        raw=dict(prefixes=store,source=digest(source),stage=0)
        write(early,raw)
        del store
    initial=all(au.cert.values())
    ranks=[min(("A","B"),key=lambda k:(tscore(au.bits[k],w),k)) for w in (False,True)]
    slot=1
    if arm=="ADAPT":
        (review,value),spent=joint(pub,au.cert)
        work["planning_states"]+=spent
    else:
        review=ranks[int(arm in ("W0","W1"))]
        work["ranking_evals"]+=2
    assert au.review(review)
    after_review=dict(au.cert)
    au.change()
    packets=au.offer()
    if early is not None:
        raw=json.loads(early.read_text())
        assert raw["source"]==digest(source) and raw["stage"]==0
        store=raw["prefixes"]
        au.trace.append(["restore_early_receipt",digest(raw),early.stat().st_size])
    # Both ordinary and LAU use a real event index. One stores by receipt ID;
    # the other also indexes dependency/version, updating one set per key.
    index={}
    side={}
    for pkt in packets:
        if pkt[1] in index:
            au.trace.append(["duplicate_notice",pkt[0],pkt[1]])
            continue
        index[pkt[1]]=pkt
        work["index_writes"]+=1
        if arm in ("E1","W1"):
            for dep,v in pkt[2]:
                side.setdefault(f"{dep}@{v}",[]).append(pkt[1])
                work["dependency_writes"]+=1
    peak=len(packed([store,index,side]))
    blocked=set()
    for key,v in au.vers.items():
        if not au.cert[key] or v!=1:
            blocked.add(f"{key}@1")
    if arm in ("E1","W1"):
        excluded={p for k in blocked for p in side.get(k,[])}
        work["dependency_reads"]+=len(blocked)
    else:
        excluded=set()
    legal={}
    for ref,pkt in index.items():
        if ref in excluded: continue
        work["eligibility_checks"]+=1
        if au.legal(pkt): legal[pkt[0]]=pkt
        else: au.trace.append(["ineligible_notice",pkt[0],pkt[2]])
    assert set(legal)==set(visible(pub,au.cert))
    if arm=="ADAPT":
        (val,cost,selection),spent=decide_buy(legal,3,21)
        work["planning_states"]+=spent
    else:
        selection=order_station(legal)
        work["menu_ranked"]+=len(legal)
    if not selection: selection=None
    if selection:
        rec=au.buy(legal[selection])
        assert rec
        peak=max(peak,len(packed([store,index,side,rec])))
        au.deploy(rec,list(store[rec[2]]))
        # Budget safety: another whole suffix would exceed 3; do not actually pay or buy.
        if len(legal)>1:
            rejected=next(x for x in sorted(legal) if x!=selection)
            assert au.buy(legal[rejected]) is None
    assert peak <= 4096
    records=[]
    groups={}
    for key in ("A","B","P","X","Y"):
        q=spec["triples"][key if key in ("A","B") else spec["owner"][key]]
        hold=q["oldhold"] if key in ("A","B") else q["hold"]
        for x in hold:
            if key in ("A","B"):
                p=list(store[key])+[x] if au.cert[key] else None
            else:
                p=au.cap[1]+[x] if au.cap and au.cap[0]==key and x in au.cap[2] else None
            groups.setdefault(key,[]).append(len(records))
            records.append([q["prefix"][0],x,p])
    return dict(mode=spec["mode"],arm=arm,snapshot=digest(source),partition=spec["raw"],
                shared_initial=initial,ranks=ranks,review=review,after_review=after_review,
                final_cert=au.cert,packets=packets,menu=sorted(legal),select=selection,
                cap=au.cap,spend=au.debits,bytes=peak,work=dict(work),trace=au.trace,
                submits=records,groups=groups,cpu_ns=time.process_time_ns()-start)

def execute(family,root,job,job_id,source_hash):
    graph,_=load(family,root)
    specs=list(build(family,root))
    j=Path(job); j.mkdir(parents=True,exist_ok=True)
    marker=j/"state.json"
    def status(phase,last,cur=None):
        acc=0
        for log in j.glob("*.debits.jsonl"):
            acc+=sum(json.loads(v)[1] for v in log.read_text().splitlines())
        write(marker,dict(job=job_id,source=source_hash,family=family,status=phase,
                          checked=now(),spent=acc,last_good=last,active=cur))
    status("running",None)
    totals=[]
    started=time.monotonic()
    for spec in specs:
        mode=spec["mode"]
        source_file=j/(mode+".source.json")
        s_log=j/(mode+".source.debits.jsonl")
        if not source_file.exists():
            if s_log.exists() and s_log.stat().st_size:
                raise RuntimeError("unresolved source debit journal: "+str(s_log))
            au=Authority(spec,graph,None)
            seed=au.seed()
            with s_log.open("w") as f:
                for k,values in seed.items():
                    for x,out in zip(spec["triples"][k]["history"],values):
                        f.write(json.dumps(["source",1,k,x,out])+"\n")
            write(source_file, dict(bits=seed,hash=digest(seed),spec=spec))
        saved=json.loads(source_file.read_text())
        assert saved["spec"]==json.loads(packed(spec)) and saved["hash"]==digest(saved["bits"])
        for arm in ARMS:
            key=mode+"-"+arm
            out=j/(key+".json")
            log=j/(key+".debits.jsonl")
            if not out.exists():
                status("running",totals[-1][0] if totals else None,key)
                if log.exists() and log.stat().st_size:
                    status("unresolved_partial",totals[-1][0] if totals else None,key)
                    raise RuntimeError("reconcile charged partial journal before retry: "+str(log))
                with log.open("x" if not log.exists() else "w") as f:
                    def book(epoch,amount,action):
                        f.write(json.dumps([epoch,amount,action])+"\n")
                        f.flush(); os.fsync(f.fileno())
                    row=worker(spec,graph,saved["bits"],arm,book,
                               j/(key+".early.json") if family=="grqc" else None)
                row["tx_sha"]=digest(log.read_text())
                write(out,row)
            got=json.loads(out.read_text())
            assert got["tx_sha"]==digest(log.read_text()) and got["snapshot"]==saved["hash"]
            totals.append((key,got))
            status("running",key)
    # One-way grader call, done only after all policy outputs have been sealed to disk.
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    payload=b"".join(packed(r["submits"])+b"\n" for _,r in totals)
    vals=subprocess.check_output([sys.executable,str(Path(__file__).with_name("grade.py")),family,root],
                                 input=payload)
    grad=[json.loads(line) for line in vals.splitlines()]
    assert len(grad)==len(totals)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    write(j/"grades.json",dict(received=grad,order=[k for k,_ in totals],bytes=len(payload),
         cpu_s=(after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime)))
    write(j/"exact.json",calibration([{k:x[k] for k in ("mode","deps","events","pri","stale","revoke")} for x in specs]))
    write(j/"physical.json",dict(wall_s=time.monotonic()-started,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                 version=sys.version,job=job_id))
    status("complete",totals[-1][0])
    print(json.loads(marker.read_text()),flush=True)

if __name__=="__main__":
    execute(*sys.argv[1:])
