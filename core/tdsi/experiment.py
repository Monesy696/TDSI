"""EXP-001 pilot harness. Hidden cases never enter Agent.solve or learning."""
from __future__ import annotations
import argparse, csv, hashlib, json, random, statistics, time
from pathlib import Path
from collections import Counter
from .core import Agent, World, Problem, Meter, MOD, ANCHORS, PRIMS

# Tasks are reference compositions; programs are never passed to the agent.
STABLE=[('step','double'),('double','step'),('square','step'),('neg','jump'),('jump','double'),('step','step'),('double','double'),('square','neg')]
NOVEL=[('step','double','square'),('square','step','double'),('neg','jump','square'),('double','step','square','neg'),('square','step','double','step'),('jump','double','square','step'),('step','step','double','square'),('double','double','step','square')]
PROBE=[('step','double'),('square','step'),('neg','jump'),('double','double'),('step','double','square'),('square','step','double'),('neg','jump','square'),('square','step','double','step'),('double','step','square','neg'),('jump','double','square','step'),('step','double','square','neg','jump'),('square','step','double','square','neg')]

def reference(program,x):
    # Separate canonical semantics; the environment may drift, reference doesn't.
    for p in program:
        if p=='step': x=(x+1)%MOD
        elif p=='jump': x=(x+3)%MOD
        elif p=='double': x=(2*x)%MOD
        elif p=='neg': x=(-x)%MOD
        elif p=='square': x=(x*x)%MOD
        else: raise ValueError(p)
    return x

def make_case(program, seed):
    rng=random.Random(seed)
    available=[i for i in range(MOD) if i not in ANCHORS]; rng.shuffle(available)
    train=tuple((x,reference(program,x)) for x in available[:4])
    val=tuple((x,reference(program,x)) for x in ANCHORS)
    hidden=tuple((x,reference(program,x)) for x in available[4:])
    return Problem(train,val),hidden

def exact_hidden(agent,prog,hidden,world):
    if prog is None: return False,0
    # Exhaustive disjoint remainder of the finite input domain; no feedback to agent.
    m=Meter(1_000_000)
    ok=agent.matches(prog,hidden,world,m,'hidden_case')
    return ok,m.used

def schedule(seed):
    rng=random.Random(seed)
    stable=STABLE.copy(); novel=NOVEL.copy(); rng.shuffle(stable);rng.shuffle(novel)
    # Same paired schedule, all arms. Revisit each base and advanced task after drift.
    return [('stable',p) for p in stable+stable]+[('novel',p) for p in novel]+[('drift',p) for p in stable+novel]

def probe(agent,world,seed,budget):
    wins=0; unseen_wins=0; work=0; eval_work=0
    for j,p in enumerate(PROBE):
        # Clone state separately for each problem; probe has no learning or persistence.
        a=Agent.restore(agent.snapshot()); problem,hidden=make_case(p,seed*10000+5000+j)
        sol,m=a.solve(problem,world,budget,learn=False); ok,ec=exact_hidden(a,sol,hidden,world)
        wins+=int(ok); unseen_wins+=int(ok and p not in STABLE and p not in NOVEL);work+=m.used;eval_work+=ec
    return wins,len(PROBE),unseen_wins,work,eval_work

def run(out:Path,seeds:int,budget:int,probe_budget:int):
    out.mkdir(parents=True,exist_ok=True); rows=[]; snapshots=[]; checks=[]; events=[]; elapsed=[]
    for seed in range(seeds):
        for arm in 'ABCD':
            start=time.perf_counter(); a=Agent(arm); w=World(); total=0; stage=None
            def checkpoint(label):
                wins,n,unseen,pc,ec=probe(a,w,seed,probe_budget)
                checks.append({'seed':seed,'arm':arm,'checkpoint':label,'wins':wins,'n':n,'unseen_wins':unseen,'growth_work':total,'probe_work':pc,'hidden_work':ec,'nodes':len(a.nodes),'tau':sum(n.status=='TAU' for n in a.nodes.values())})
            checkpoint('initial')
            for j,(phase,p) in enumerate(schedule(seed)):
                if stage and stage!=phase: checkpoint(stage)
                stage=phase; w.drift=phase=='drift'
                problem,hidden=make_case(p,seed*10000+j)
                sol,m=a.solve(problem,w,budget); ok,ec=exact_hidden(a,sol,hidden,w); total+=m.used
                rows.append({'seed':seed,'arm':arm,'task':j,'phase':phase,'target_id':'-'.join(p),'solved':int(ok),'selected':int(sol is not None),'work':m.used,'hidden_work':ec,'nodes':len(a.nodes),'tau':sum(n.status=='TAU' for n in a.nodes.values()),'used_macro':int(bool(sol and any(x not in PRIMS for x in sol))), 'work_detail':dict(m.counts),'solution':list(sol or ())})
            checkpoint(stage)
            snapshots.append({'seed':seed,**a.snapshot()}); events.extend({'seed':seed,'arm':arm,**e} for e in a.events)
            elapsed.append({'seed':seed,'arm':arm,'wall_seconds_including_probes':time.perf_counter()-start})
    def writecsv(name, data):
        with (out/name).open('w',encoding='utf-8',newline='') as f:
            wr=csv.DictWriter(f,fieldnames=list(data[0]));wr.writeheader()
            for r in data: wr.writerow({k:json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v for k,v in r.items()})
    writecsv('tasks.csv',rows);writecsv('checkpoints.csv',checks);writecsv('timing.csv',elapsed)
    (out/'events.jsonl').write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in events),encoding='utf-8')
    (out/'states.json').write_text(json.dumps(snapshots,indent=2,sort_keys=True),encoding='utf-8')
    summary=[]
    for arm in 'ABCD':
        r=[x for x in rows if x['arm']==arm]; c=[x for x in checks if x['arm']==arm]; ini=[x for x in c if x['checkpoint']=='initial']; last=[x for x in c if x['checkpoint']=='drift']; stable=[x for x in c if x['checkpoint']=='stable']; novel=[x for x in c if x['checkpoint']=='novel']
        avg=lambda xs,k:statistics.mean(x[k] for x in xs)
        summary.append({'arm':arm,'tasks':len(r),'solved':sum(x['solved'] for x in r),'accuracy':avg(r,'solved'),'mean_growth_work':avg(last,'growth_work'),'initial_probe':avg(ini,'wins'),'stable_probe':avg(stable,'wins'),'novel_probe':avg(novel,'wins'),'final_probe':avg(last,'wins'),'mean_final_nodes':avg(last,'nodes'),'predrift_growth_efficiency_per_1000_work':statistics.mean((b['wins']-a['wins'])*1000/max(b['growth_work'],1) for a,b in zip(ini,novel)), 'mean_predrift_work':avg(novel,'growth_work'), 'predrift_unseen_probe':avg(novel,'unseen_wins'), 'drift_unseen_probe':avg(last,'unseen_wins'),**{p+'_accuracy':avg([x for x in r if x['phase']==p],'solved') for p in ('stable','novel','drift')}})
    writecsv('summary.csv',summary)
    paired=[{'seed':s,'D_minus_C_solved':sum(x['solved'] for x in rows if x['seed']==s and x['arm']=='D')-sum(x['solved'] for x in rows if x['seed']==s and x['arm']=='C'),'D_minus_C_final_probe':next(x['wins'] for x in checks if x['seed']==s and x['arm']=='D' and x['checkpoint']=='drift')-next(x['wins'] for x in checks if x['seed']==s and x['arm']=='C' and x['checkpoint']=='drift'),'D_minus_C_work':next(x['growth_work'] for x in checks if x['seed']==s and x['arm']=='D' and x['checkpoint']=='drift')-next(x['growth_work'] for x in checks if x['seed']==s and x['arm']=='C' and x['checkpoint']=='drift')} for s in range(seeds)]
    writecsv('paired_D_C.csv',paired)
    (out/'config.json').write_text(json.dumps({'seeds':list(range(seeds)),'per_task_budget':budget,'per_probe_budget':probe_budget,'tasks_per_arm_seed':len(schedule(0)),'probe_count':len(PROBE),'code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(__file__).with_name('core.py'))}},indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,default=20);p.add_argument('--budget',type=int,default=1800);p.add_argument('--probe-budget',type=int,default=650);p.add_argument('--out',type=Path,default=Path('results/pilot')); a=p.parse_args()
    if not 1<=a.seeds<=200 or min(a.budget,a.probe_budget)<1: p.error('seeds 1..200, positive budgets')
    run(a.out,a.seeds,a.budget,a.probe_budget)
