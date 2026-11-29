"""Bounded learner. Its interface receives examples and versions only."""
from collections import Counter
from itertools import product
import json
import math

from world import DEPTH, N, OPS

ARMS = {
    "F": (False,False,False,False,False),
    "C-E": (True,False,False,True,False),
    "T-E": (True,False,False,True,True),
    "C-R": (True,True,False,True,False),
    "T-R": (True,True,False,True,True),
    "C-R-sort": (True,True,True,True,False),
    "C-E-no-dedup": (True,False,False,False,False),
    "T-R-no-gate": (True,True,False,True,True),
    "T-R-no-transfer": (True,True,False,True,True),
}

class Limit(Exception):
    pass

class Meter:
    def __init__(self, total, per_task):
        self.total, self.per_task = total, per_task
        self.count = Counter()
        self.used = 0
        self.start = 0

    def charge(self, category, steps=1):
        if self.used+steps > self.total:
            raise Limit("cumulative")
        if self.used+steps-self.start > self.per_task:
            raise Limit("task")
        self.count[category] += steps
        self.used += steps

def apply(word, x, drift, meter):
    for op in word:
        meter.charge("primitive")
        if op == 0:
            x = (x+1+int(drift)) % N
        elif op == 1:
            x = {0:1,1:0}.get(x,x)
        elif op == 2:
            x = {2:3,3:2,5:6,6:5}.get(x,x)
        elif op == 3:
            x = {1:2,2:1,3:4,4:3,7:8,8:7}.get(x,x)
        else:
            x = N-1-x
    return x

def match(word, anchors, drift, meter, category):
    for x,y in anchors:
        meter.charge(category)
        if apply(word,x,drift,meter) != y:
            return False
    return True

def transaction(state, examples, drift, meter, arm, learn, tick, trace):
    library,retrieve,sort,dedup,dynamic = ARMS[arm]
    # Copy before transaction. Mutations become visible only after a legal commit.
    serialized = json.dumps(state,separators=(",",":"))
    meter.charge("state_copy_bytes",max(1,math.ceil(len(serialized)/64)))
    local = json.loads(serialized)
    eligible = []
    approved = set()
    for node in local if library else ():
        word = tuple(node["word"])
        meter.charge("index_lookup")
        stale = node["version"] != int(drift) and (0 in word or arm.endswith("no-transfer"))
        gate = not dynamic or arm.endswith("no-gate") or all(p in approved for p in node["parents"])
        if dynamic:
            meter.charge("authorization", 1+len(node["parents"]))
        if stale or (dynamic and node["active"] and tick-node["epoch"]>=20):
            valid = match(word,node["anchors"],drift,meter,"recheck")
            meter.charge("evidence_update",1+int(dynamic))
            if dynamic:
                meter.charge("calibration_calls")
            if node["active"] and not valid:
                trace["withdrawn"].append(node["id"])
            node.update(active=valid,version=int(drift),epoch=tick)
        if node["active"] and gate:
            approved.add(node["id"])
            eligible.append((word,node["id"]))
        else:
            trace["denied"].append(word)
    if retrieve:
        scored = []
        for index,(word,key) in enumerate(eligible):
            meter.charge("retrieval_score")
            score = sum(apply(word,x,drift,meter)==y for x,y in examples[:2])
            scored.append((score,index,word,key))
        # Same membership for sorted and unsorted variants. Reserve one slot for exploration.
        ranked = []
        for item in scored:
            j = len(ranked)
            while j:
                meter.charge("rank_comparison")
                if ranked[j-1][:2] >= (item[0],-item[1]):
                    break
                j -= 1
            ranked.insert(j,(item[0],-item[1],item[2],item[3]))
        top = ranked[:3]
        rest = [r for r in ranked[3:]]
        if rest:
            top += [rest[tick%len(rest)]]
        chosen = {r[3] for r in top}
        trace["excluded"] = [word for word,key in eligible if key not in chosen]
        eligible = [(r[2],r[3]) for r in top] if sort else [(w,k) for w,k in eligible if k in chosen]
    trace["eligible"] = len(eligible)
    atoms = [((op,),None) for op in OPS]
    symbols = eligible+atoms
    visited = set()
    for length in range(1,DEPTH+1):
        for parts in product(symbols,repeat=length):
            meter.charge("candidate")
            meter.charge("expand",length)
            word = tuple(op for part,_ in parts for op in part)
            if len(word)>DEPTH:
                continue
            repeated = word in visited
            meter.charge("duplicate_check")
            visited.add(word)
            if repeated:
                trace["duplicates"] += 1
                if dedup:
                    continue
            if not match(word,examples[:4],drift,meter,"fit"):
                continue
            if not match(word,examples[4:],drift,meter,"validate"):
                continue
            trace["parents"] = [key for _,key in parts if key is not None]
            if learn and library and len(word)>1 and len(local)<20:
                for node in local:
                    meter.charge("index_update_compare")
                    if tuple(node["word"])==word:
                        break
                else:
                    node = dict(id=len(local),word=word,anchors=examples,parents=trace["parents"],
                                version=int(drift),epoch=tick,active=True)
                    meter.charge("index_update")
                    meter.charge("persist_bytes",math.ceil(len(json.dumps(node).encode())/64))
                    local.append(node)
            return local,word
    return local,None

def solve(state, examples, drift, meter, arm, learn, tick):
    meter.start = meter.used
    trace = dict(duplicates=0,excluded=[],denied=[],withdrawn=[],eligible=0,parents=[])
    before = meter.count.copy()
    try:
        next_state, answer = transaction(state,examples,drift,meter,arm,learn,tick,trace)
        status = "selected" if answer is not None else "exhausted_search"
    except Limit as exc:
        next_state,answer,status = state,None,str(exc)
    return next_state,answer,status,trace,dict(meter.count-before)
