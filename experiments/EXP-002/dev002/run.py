"""Execute a frozen DEV-002 development diagnostic on Linux."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

from engine import ARMS, Meter, solve
from world import fixture, cases, oracle

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE/"config.json").read_text())

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"))

def emit(record):
    print(encode(record),flush=True)

def evaluate(word, truth, drift, costs):
    if word is None:
        return False
    costs["oracle_primitive"] += len(truth)*len(word)
    costs["oracle_contract"] += 1
    return oracle(word,drift)==tuple(truth)

def worker(seed, arm, cap, condition, kind):
    resource.setrlimit(resource.RLIMIT_CPU,(CFG["cpu_s"],CFG["cpu_s"]))
    resource.setrlimit(resource.RLIMIT_AS,(CFG["address_space_bytes"],)*2)
    resource.setrlimit(resource.RLIMIT_FSIZE,(CFG["file_bytes"],)*2)
    start = time.monotonic()
    library = []
    catalog = fixture(seed)
    rng = random.Random(seed+440)
    stream = [rng.choice(catalog["discovery"]) for _ in range(CFG["fixed_tasks"])]
    costs = Counter()
    meter = Meter(cap,CFG["per_task"])
    prefix = exposed = 0
    stop = "stream_end"
    for tick, task in enumerate(stream):
        if meter.used >= cap:
            stop = "checkpoint" if not cap else "cumulative"
            break
        drift = condition=="announced" and tick>=CFG["drift_at"]
        observations = cases(task, seed*1000+tick)
        exposed += 1
        library,answer,status,trace,delta = solve(library,observations,drift,meter,arm,True,tick)
        exact = evaluate(answer,task["truth"],drift,costs)
        excluded = sum(evaluate(word,task["truth"],drift,costs) for word in trace["excluded"])
        denied = sum(evaluate(word,task["truth"],drift,costs) for word in trace["denied"])
        emit(dict(event="task",tick=tick,drift=drift,task=task["id"],examples=observations,
                  answer=answer,exact=exact,status=status,trace=trace,work=delta,
                  selected_uses_library=bool(trace["parents"]),
                  wrong_authorized_solution=bool(answer is not None and trace["parents"] and not exact),
                  excluded_direct_solutions=excluded,denied_direct_solutions=denied))
        if status=="cumulative":
            stop=status
            break
        prefix += 1
    suites = {}
    for phase in (("static",) if condition=="static" else ("static","drift")):
        drift = phase=="drift"
        if condition=="announced" and prefix>CFG["drift_at"] and not drift:
            continue
        suites[phase] = {}
        for split in ("transfer","validation","discovery"):
            accepted = []
            for i,task in enumerate(catalog[split]):
                probe = Meter(CFG["probe"],CFG["probe"])
                observation = cases(task, seed*1000+700+i)
                _,answer,status,trace,delta = solve(library,observation,drift,probe,arm,False,prefix)
                exact = evaluate(answer,task["truth"],drift,costs)
                costs.update({"probe_"+k:v for k,v in delta.items()})
                if exact:
                    accepted.append(task["id"])
                emit(dict(event="probe",split=split,phase=phase,task=task["id"],tier=task["tier"],
                          examples=observation,answer=answer,status=status,exact=exact,trace=trace,work=delta))
            suites[phase][split] = accepted
    usage = resource.getrusage(resource.RUSAGE_SELF)
    emit(dict(event="final",seed=seed,arm=arm,cap=cap,condition=condition,kind=kind,
              used=meter.used,left=cap-meter.used,counts=meter.count,prefix=prefix,exposed=exposed,
              stop=stop,library=library,suites=suites,evaluation_cost=costs,
              cpu_s=usage.ru_utime+usage.ru_stime,rss_bytes=usage.ru_maxrss*1024,
              worker_wall_s=time.monotonic()-start))

def main(out):
    source = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    paths = sorted(p for p in HERE.iterdir() if p.suffix in {".py",".json"})
    manifest = dict(source=source, python=sys.version, machine=os.uname()._asdict() if hasattr(os.uname(),"_asdict") else list(os.uname()),
                    config=CFG, sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                    command=[sys.executable,*sys.argv],pid=os.getpid())
    (out/"manifest.json").write_text(encode(manifest)+"\n")
    catalogs = {s:fixture(s) for s in CFG["seeds"]}
    (out/"catalogs.json").write_text(encode(catalogs)+"\n")
    from analysis import summarize
    raw = out/"workers"
    raw.mkdir()
    attempts = []
    stored = sum(p.stat().st_size for p in out.iterdir() if p.is_file())
    for seed in CFG["seeds"]:
        arms = list(ARMS)
        random.Random(seed+123).shuffle(arms)
        jobs = [(cap,"static","frontier") for cap in CFG["caps"]]
        jobs += [(0,"announced","frontier")]
        jobs += [(CFG["fixed_cap"],c,"fixed") for c in CFG["conditions"]]
        for arm in arms:
            for cap,condition,kind in jobs:
                stem = f"{seed}-{arm}-{cap}-{condition}-{kind}"
                path = raw/(stem+".jsonl")
                err = raw/(stem+".stderr")
                record = dict(name=stem,seed=seed,arm=arm,cap=cap,condition=condition,kind=kind)
                if stored+2*CFG["file_bytes"]>CFG["run_storage_bytes"]:
                    attempts.append(dict(record,status="storage_limit"))
                    continue
                t = time.monotonic()
                parent_cpu = time.process_time()
                command = [sys.executable,"-B",__file__,"--worker",str(seed),arm,str(cap),condition,kind]
                try:
                    with path.open("wb") as stream, err.open("wb") as errors:
                        result = subprocess.run(command,stdout=stream,stderr=errors,timeout=CFG["wall_s"])
                    status = "ok" if result.returncode==0 else f"exit_{result.returncode}"
                except subprocess.TimeoutExpired:
                    status = "wall_timeout"
                size = path.stat().st_size + err.stat().st_size
                stored += size
                attempts.append(dict(record,status=status,wall_s=time.monotonic()-t,
                                     monitor_cpu_s=time.process_time()-parent_cpu,output_bytes=size,command=command))
    (out/"attempts.json").write_text(encode(attempts)+"\n")
    summarize(out,attempts)

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        _,_,seed,arm,cap,condition,kind = sys.argv
        worker(int(seed),arm,int(cap),condition,kind)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("output",type=Path)
        args = parser.parse_args()
        main(args.output)
