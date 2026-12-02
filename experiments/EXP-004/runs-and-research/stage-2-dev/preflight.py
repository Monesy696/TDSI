"""Bounded synthetic development driver. Standard library, no network."""
from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, product
import argparse
import copy
import json
from math import sqrt
from pathlib import Path
import random
import resource
import subprocess
import sys
import time
import tracemalloc

ARMS = ("E0","W0","E1","W1","ADAPT")
MODES = ("timely","competition","missing","duplicate","stale","bad_path")
KEYS = ("A","B","V","P","X")
CAPS = (30,30,30)
TESTS = 20

def blob(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",",":")).encode()

def run_chain(parts,x):
    for a,b in parts:
        x = (a*x+b) % 101
    return x

def reference(parts,x):
    # Independent expression evaluation, not the executor's iterative reductions.
    if len(parts) == 2:
        (a,b),(c,d) = parts
        return (c*a*x+c*b+d) % 101
    (a,b),(c,d),(e,f) = parts
    return (e*c*a*x+e*c*b+e*d+f) % 101

def lower(s,n):
    if not n: return 0.
    z = 1.959963984540054
    r = s/n
    return (r+z*z/(2*n)-z*sqrt(r*(1-r)/n+z*z/(4*n*n)))/(1+z*z/n)

def gate(bits):
    n, s = len(bits), bits.count("1")
    return n >= 20 and 20*s >= 17*n and lower(s,n) >= .60

def score(bits, weighted):
    s, n = bits.count("1"), len(bits)
    return F(s+2, 4+s+2*(n-s)) if weighted else F(s+2,4+n)

def rank(ab,weighted):
    return min(ab, key=lambda key: (score(ab[key],weighted),key))

def exact(menu, budget, future):
    """Independent exhaustive subsets of public two-epoch feasible purchases."""
    states = []
    for length in range(len(menu)+1):
        for wanted in combinations(sorted(menu), length):
            cost = sum(menu[k][0] for k in wanted)
            if cost <= budget and length*TESTS <= future:
                states.append((sum(menu[k][1] for k in wanted),cost,wanted))
    return min(states,key=lambda x:(-x[0],x[1],x[2]))

def beam(menu,budget,future, width=4):
    """Keep wait and feasible prefix states; replan from public remaining state."""
    states, expansions = [(0,0,())], 0
    for k,(price,value) in sorted(menu.items()):
        grown = []
        for u,c,keys in states:
            expansions += 2
            grown.append((u,c,keys))
            if c+price <= budget and (len(keys)+1)*TESTS <= future:
                grown.append((u+value,c+price,keys+(k,)))
        states = sorted(grown,key=lambda x:(-x[0],x[1],x[2]))[:width]
    return states[0], expansions

@dataclass
class Ledger:
    stage: int = 0
    obs: list = field(default_factory=lambda:[0,0,0])
    reserve: list = field(default_factory=lambda:[0,0,0])
    txn: dict = field(default_factory=dict)
    reject: list = field(default_factory=list)
    work: Counter = field(default_factory=Counter)
    peak_store: int = 0

    def pay(self,tid,amount,reserved=False):
        self.work["ledger_checks"] += 1
        phase = self.stage
        cap = CAPS[phase]
        already = self.reserve[phase] if reserved else self.obs[phase]-self.reserve[phase]
        bound = cap//10 if reserved else cap-cap//10
        if tid in self.txn or sum(self.obs)+amount>sum(CAPS) or already+amount>bound:
            self.reject.append(tid)
            return False
        self.obs[phase] += amount
        if reserved: self.reserve[phase] += amount
        self.txn[tid] = [phase,amount,int(reserved)]
        return True

def register_receipt(store, receipt, ledger, versions):
    ledger.work["receipt_checks"] += 1
    route, version, piece, pair = receipt
    key = (route,version,piece)
    if versions.get(route) != version:
        ledger.work["stale_receipts"] += 1
        return False
    if key in store:
        ledger.work["duplicate_receipts"] += 1
        return False
    store[key] = pair
    return True

def inspect_store(store,index,ledger):
    # Shared data capacity and permitted raw store. Index bytes counted on top.
    records = [[*k,list(v)] for k,v in sorted(store.items())]
    size = len(blob([records, sorted(index)]))
    assert len(records) <= 16 and size <= 16*4096
    ledger.peak_store = max(ledger.peak_store,size)
    ledger.work["store_serializations"] += 1

def checks():
    counts = Counter()
    menus = ({},{"P":(2,8)},{"X":(3,9)},
             {"P":(2,8),"X":(3,9)},{"P":(2,9),"X":(3,8)},
             {"P":(2,8),"X":(3,8)})
    for menu,b,f in product(menus,range(7),(0,19,20,40)):
        a,n = beam(menu,b,f)
        good = exact(menu,b,f)
        assert a == good, (menu,b,f,a,good)
        counts["compared"] += 1
        counts["beam_expansions"] += n
        counts["both"] += len(good[2]) == 2
        counts["wait"] += not bool(good[2])
    assert beam({"P":(2,8),"X":(3,9)},3,20)[0][2] == ("X",)
    assert beam({"P":(2,8),"X":(3,8)},3,20)[0][2] == ("P",)
    l=Ledger()
    assert l.pay("once",2,True) and not l.pay("once",2,True)
    assert not l.pay("can't split",2,True) and l.obs == [2,0,0]
    assert not gate("1"*19) and gate("1"*17+"0"*3)
    assert not gate("1"*16+"0"*4) and not gate("1"*17+"0"*4)
    return dict(counts)

def world(high,length,mode):
    rng = random.Random(1000+100*high+10*length+MODES.index(mode))
    recipe={k:tuple((rng.randrange(1,12),rng.randrange(101)) for _ in range(length)) for k in KEYS}
    # Constructed fault schedules, not estimates of physical reliability.
    if mode in ("timely","competition","duplicate"):
        demand={"A":(19,20),"B":(28,30)}
    else:
        demand={"A":(19,20),"B":(19 if not high else 18,20)}
    initial={}
    offers={}
    source_records={}
    for key,(s,n) in demand.items():
        xs=rng.sample(range(97),n+1)
        faults=set(rng.sample(range(n),n-s))
        rows=[(x,(run_chain(recipe[key],x)+(i in faults))%101,reference(recipe[key],x))
              for i,x in enumerate(xs[:-1])]
        source_records[key]=rows
        initial[key]="".join(str(int(y==ref)) for x,y,ref in rows)
        offers[key]=[xs[-1], mode=="bad_path" and key=="B"]
    initial_hash = sha256(blob({"initial":initial,"offers":offers,"version":1})).hexdigest()
    return initial,initial_hash,offers,recipe,source_records

def trial(high,length,mode,arm,w,adverse=False):
    initial,initial_hash,offers,reference_recipe,_=w
    ledger=Ledger()
    eps=copy.deepcopy(initial)
    versions={k:1 for k in KEYS}
    cert={k:reference_recipe[k] for k in ("A","B") if gate(eps[k])}
    fees_source=sum(map(len,initial.values()))
    store={}
    index=set()
    awake=[]
    checked={}
    selected=[]
    learning_inputs={}
    outcomes={}
    eligible=tuple(sorted(cert))
    assert eligible == ("A","B")
    w0=rank(eps,False); w1=rank(eps,True)
    has_lau=arm in ("W1","E1")
    if arm=="ADAPT":
        # Ordinary priority proxy uses public rate and one optional slot.
        review=min(eligible,key=lambda k:(F(eps[k].count("1"),len(eps[k])),k))
    else:
        review=rank(eps,arm in ("W0","W1"))
    ledger.work["scored_paths"]+=len(eligible)
    assert ledger.pay("review/"+review,1)
    x,fault=offers[review]
    learning_inputs[review]=[x]
    pred=(run_chain(cert[review],x)+fault)%101
    eps[review]+=str(int(pred==reference(reference_recipe[review],x)))
    ledger.work["stage_path_evals"]+=1
    if not gate(eps[review]): del cert[review]
    for key in ("P","X"):
        receipt=(key,1,"a",reference_recipe[key][0])
        assert register_receipt(store,receipt,ledger,versions)
        if has_lau:
            index.add((key,1))
            ledger.work["index_updates"]+=1
    if mode=="duplicate":
        assert not register_receipt(store,("P",1,"a",reference_recipe["P"][0]),ledger,versions)
    inspect_store(store,index,ledger)
    assert len(store)==2
    ledger.stage=1
    v=[]
    vf={3,19,25} if high else {19,25}
    learning_inputs["V"]=[]
    for j in range(27):
        assert ledger.pay("V/"+str(j),1)
        x=(11*j+4)%97
        learning_inputs["V"].append(x)
        y=(run_chain(reference_recipe["V"],x)+(j in vf))%101
        v.append(str(int(y==reference(reference_recipe["V"],x))))
        ledger.work["stage_path_evals"]+=1
    checked["V"]="".join(v)
    assert gate(checked["V"])
    cert["V"]=reference_recipe["V"]
    if mode=="stale":
        versions["P"]=2
        if ("P",1) in index:
            index.remove(("P",1))
            ledger.work["index_updates"]+=1
        assert not register_receipt(store,("P",1,"b",reference_recipe["P"][1]),ledger,versions)
    rawmenu={}
    if mode not in ("missing","stale"):
        rawmenu["P"]=(2, 8)
    if mode=="competition":
        rawmenu["X"]=(3, 9)
    # All actors see the identical raw notice, version information and stored raw receipts.
    for key in sorted(rawmenu):
        if has_lau:
            ledger.work["index_lookups"]+=1
            available=(key,versions[key]) in index and (key,versions[key],"a") in store
        else:
            ledger.work["raw_rows_scanned"]+=len(store)
            available=any(row==(key,versions[key],"a") for row in store)
        if available:
            awake.append(key)
    menu={k:rawmenu[k] for k in awake}
    if arm=="ADAPT":
        plan,expanded=beam(menu,3,27)
        oracle=exact(menu,3,27)
        assert plan == oracle
        ledger.work["planner_expansions"]+=expanded
        chosen=plan[2]
    else:
        # Same one-step selection in LAU− and LAU+, different indexing only.
        ledger.work["ranked_gaps"]+=len(menu)
        chosen=tuple(sorted(menu)[:1])
    for key in chosen:
        assert ledger.pay("buy/"+key,menu[key][0],True)
        receipt=(key,versions[key],"b",reference_recipe[key][1])
        assert register_receipt(store,receipt,ledger,versions)
        selected.append(key)
        if mode=="duplicate":
            assert not register_receipt(store,receipt,ledger,versions)
    inspect_store(store,index,ledger)
    ledger.stage=2
    for key in selected:
        ver=versions[key]
        a,b=(store[key,ver,k] for k in ("a","b"))
        # Third dependency, if present, is a shared pre-existing public transform.
        path=(a,b)+reference_recipe[key][2:]
        if mode=="bad_path" or (adverse and key == "P"):
            # Deliberate executor mismatch despite legal receipts.
            path=(a,(b[0],b[1]+1))+reference_recipe[key][2:]
        bits=[]
        learning_inputs[key]=[]
        for i in range(TESTS):
            if not ledger.pay(key+"/"+str(i),1): break
            x=(7*i+13)%97
            learning_inputs[key].append(x)
            bits.append(str(int(run_chain(path,x)==reference(reference_recipe[key],x))))
            ledger.work["stage_path_evals"]+=1
        checked[key]="".join(bits)
        if gate(checked[key]):
            cert[key]=path
            outcomes[key]="verified"
        else:
            outcomes[key]="validation_failed"
    # Model permits expiry on the expected event batch, not perpetual re-scanning.
    ledger.work["expired_candidates"]+=sum(k not in selected for k in ("P","X"))
    # Emit locked before/after predictions. Truth grading is deferred until all actors finish.
    inputs=[97,98,99]
    def answer(snapshot):
        ledger.work["terminal_opportunities"]+=len(inputs)*len(KEYS)
        ledger.work["terminal_executes"]+=len(inputs)*len(snapshot)
        return [[run_chain(snapshot[key], x) for x in inputs] if key in snapshot else
                [None for x in inputs] for key in KEYS]
    blind_before=answer({k:reference_recipe[k] for k in ("A","B")})
    blind_after=answer(cert)
    return dict(cell=f"{'high' if high else 'low'}-{length}",mode=mode,arm=arm,
                snap=initial_hash,source=initial,source_cost=fees_source,
                review=review,ranks=[w0,w1],review_bits=eps[review],
                eligible=list(eligible), offered=rawmenu,legal=awake,
                signal=awake if has_lau else [],selected=selected,checked=checked,
                outcomes=outcomes,obs=ledger.obs,reserve=ledger.reserve,
                tx=ledger.txn,rejected=ledger.reject,bytes=ledger.peak_store,work=ledger.work,
                answers=[blind_before,blind_after],learning_inputs=learning_inputs),inputs,[reference_recipe[k] for k in KEYS]

def main(dest, adverse=False):
    dest.mkdir(parents=True,exist_ok=True)
    started=time.perf_counter()
    cpu_started=time.process_time()
    rowfiles={}
    pending=[]
    source=[]
    model=checks()
    for high,length in product((False,True),(2,3)):
        for mode in (("competition",) if adverse else MODES):
            wc=time.process_time_ns()
            w=world(high,length,mode)
            source.append(dict(cell=f"{'high' if high else 'low'}-{length}",mode=mode,
                               snap=w[1],reviews=w[2],episodes=w[4],source_cpu_ns=time.process_time_ns()-wc))
            for arm in ARMS:
                tracemalloc.start()
                clk=time.perf_counter_ns(); c=time.process_time_ns()
                row,inputs,refs=trial(high,length,mode,arm,w,adverse)
                row["perf"]=[time.perf_counter_ns()-clk,time.process_time_ns()-c,
                             tracemalloc.get_traced_memory()[1]]
                tracemalloc.stop()
                pending.append((row,inputs,refs))
    # Separate evaluator process reads predictions once, after every learning run.
    gradetime=time.perf_counter()
    payload=b"".join(blob({"inputs":xs,"reference":ref,"answers":ans})+b"\n"
                      for row,xs,ref in pending for ans in row["answers"])
    out=subprocess.check_output([sys.executable,str(Path(__file__).with_name("grade.py"))],input=payload)
    gradelapsed=time.perf_counter()-gradetime
    grader_rows=[json.loads(line) for line in out.splitlines()]
    assert len(grader_rows)==len(pending)*2
    for n,(row,xs,ref) in enumerate(pending):
        row["terminal"]=grader_rows[2*n:2*n+2]
        row["terminal_inputs"]=xs
        row["terminal_reference"]=ref
        rowfiles.setdefault(row["cell"],[]).append(row)
    for cell,rows in rowfiles.items():
        (dest/f"raw-{cell}.jsonl").write_bytes(b"".join(blob(row)+b"\n" for row in rows))
    (dest/"source.jsonl").write_bytes(b"".join(blob(row)+b"\n" for row in source))
    children=resource.getrusage(resource.RUSAGE_CHILDREN)
    (dest/"environment.json").write_bytes(blob(dict(
        python=sys.version,platform=sys.platform,closed_model=model,process_cpu_s=time.process_time()-cpu_started,
        grader_duration_s=gradelapsed,grader_cpu_s=children.ru_utime+children.ru_stime,
        grader_peak_rss_kib=children.ru_maxrss,process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        total_wall_s=time.perf_counter()-started,grading_bytes=len(payload),
        outputs={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(dest.glob("*.jsonl"))}))+b"\n")

if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--adverse",action="store_true")
    config=arg.parse_args()
    main(config.out,config.adverse)
