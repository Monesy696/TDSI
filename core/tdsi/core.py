"""CPU-only TDSI pilot. No eval/exec or model weights; bounded typed DSL."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb
from typing import Callable

MOD = 97
PRIMS = ('step', 'jump', 'double', 'neg', 'square')
ANCHORS = (0, 1, 2, 5, 11, 23, 41, 67)
Q_MIN = .70
MAX_NODES = 24
AUDIT_INTERVAL = 6

class Exhausted(Exception):
    pass

@dataclass
class Meter:
    limit: int
    counts: Counter = field(default_factory=Counter)
    @property
    def used(self): return sum(self.counts.values())
    def charge(self, kind, n=1):
        if self.used + n > self.limit: raise Exhausted
        self.counts[kind] += n

@lru_cache(maxsize=4096)
def beta_lower(s: int, f: int, tail: float=.05) -> float:
    """Beta(1+s,1+f) lower quantile using the integer-shape binomial identity."""
    a, n = 1+s, s+f+1
    lo, hi = 0., 1.
    for _ in range(45):
        p = (lo+hi)/2
        cdf = sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(a,n+1))
        if cdf < tail: lo = p
        else: hi = p
    return (lo+hi)/2

@dataclass
class World:
    drift: bool = False
    @property
    def versions(self): return {p: int(self.drift and p == 'step') for p in PRIMS}
    def primitive(self, p, x):
        if p == 'step': return (x+(2 if self.drift else 1)) % MOD
        if p == 'jump': return (x+3)%MOD
        if p == 'double': return 2*x%MOD
        if p == 'neg': return -x%MOD
        if p == 'square': return x*x%MOD
        raise ValueError(p)

@dataclass(frozen=True)
class Problem:
    train: tuple[tuple[int,int], ...]
    validation: tuple[tuple[int,int], ...]

@dataclass
class Node:
    id: str
    program: tuple[str,...]
    spec: tuple[tuple[int,int], ...]
    deps: tuple[str,...]
    primitive_versions: dict[str,int]
    version: int = 1
    domain: str = 'Z/97Z -> Z/97Z'
    evidence: dict[int,bool] = field(default_factory=dict)
    status: str = 'TAU'
    last_audit: int = 0
    context: int = 0
    @property
    def successes(self): return sum(self.evidence.values())
    @property
    def failures(self): return len(self.evidence)-self.successes
    @property
    def q(self): return beta_lower(self.successes,self.failures)
    @property
    def signature(self): return tuple(y for _,y in self.spec)

class Agent:
    """A: primitive search; B: persistent macros; C: contextual audit; D: explicit dependency authorization."""
    def __init__(self, arm: str):
        assert arm in 'ABCD'
        self.arm=arm; self.nodes: dict[str,Node]={}; self.epoch=0; self.tick=0; self.next_id=0
        self.events=[]
    def log(self, action, **kw):
        self.events.append({'tick':self.tick,'action':action,**kw})
    def evaluate(self, program, x, world, meter):
        for symbol in program:
            if symbol in PRIMS:
                meter.charge('primitive'); x=world.primitive(symbol,x)
            else:
                meter.charge('macro'); x=self.evaluate(self.nodes[symbol].program,x,world,meter)
        return x
    def matches(self, program, cases, world, meter, kind):
        for x,y in cases:
            meter.charge(kind)
            if self.evaluate(program,x,world,meter)!=y: return False
        return True
    def primitive_deps(self, program):
        out=set()
        for p in program:
            if p in PRIMS: out.add(p)
            else: out.update(self.nodes[p].primitive_versions)
        return out
    def audit(self, n, world, meter):
        fresh={}
        for x,y in n.spec:
            meter.charge('audit_case'); fresh[x]=self.evaluate(n.program,x,world,meter)==y
        # Repeat tests overwrite identical evidence rather than inflating sample counts.
        n.evidence=fresh
        n.last_audit=self.tick; n.context=self.epoch
        n.status='TAU' if all(fresh.values()) and n.q>=Q_MIN else 'LAU'
        self.log('audit',node=n.id,status=n.status,lower=n.q)
        return n.status=='TAU'
    def invalidate(self, ids, meter):
        affected=set(ids)
        # Dependency graph is acyclic: newly allocated nodes only refer to earlier IDs.
        for n in self.nodes.values():
            meter.charge('dependency_check')
            if any(d in affected for d in n.deps): affected.add(n.id)
        meter.charge('revoke',len(affected))
        for i in sorted(affected):
            n=self.nodes[i]
            n.status='LAU'; n.evidence={}; n.last_audit=self.tick
            self.log('revoke',node=i)
    def prepare(self, world, meter):
        self.tick+=1
        current=int(world.drift)
        if current!=self.epoch:
            if self.arm=='C':
                meter.charge('context_reset',len(self.nodes))
                for n in self.nodes.values():
                    n.evidence={}; n.status='LAU'; n.last_audit=-AUDIT_INTERVAL
            if self.arm=='D':
                changed=[]
                for n in self.nodes.values():
                    meter.charge('version_check')
                    if any(world.versions[p]!=v for p,v in n.primitive_versions.items()): changed.append(n.id)
                self.invalidate(changed,meter)
                # Explicit primitive-version provenance permits conditional evidence transfer.
                for n in self.nodes.values():
                    if n.id not in changed: n.context=current
                    else: n.last_audit=-AUDIT_INTERVAL
            self.epoch=current
        if self.arm in 'CD':
            for n in self.nodes.values():
                meter.charge('policy_check')
                if self.tick-n.last_audit>=AUDIT_INTERVAL:
                    # D does not re-authorize a composite while its declared dependencies are not authorized.
                    if self.arm=='D' and any(self.nodes[d].status!='TAU' for d in n.deps):
                        meter.charge('defer_audit'); n.status='LAU'; n.evidence={}; n.last_audit=self.tick
                        self.log('defer_audit',node=n.id); continue
                    # Both C and D get the same underlying audit data.
                    ok=self.audit(n,world,meter)
                    if ok and self.arm=='D':
                        n.primitive_versions={p:world.versions[p] for p in n.primitive_versions}
                    if not ok and self.arm=='D':
                        children=[m.id for m in self.nodes.values() if n.id in m.deps and m.status=='TAU']
                        if children: self.invalidate(children,meter)
        symbols=list(PRIMS)
        if self.arm=='A': return symbols
        authorized=set()
        for n in self.nodes.values():
            meter.charge('library_scan')
            if self.arm=='B' or (n.status=='TAU' and n.q>=Q_MIN and n.context==self.epoch and (self.arm!='D' or (all(world.versions[p]==v for p,v in n.primitive_versions.items()) and all(d in authorized for d in n.deps)))):
                symbols.append(n.id); authorized.add(n.id)
        return symbols
    def promote(self, program, problem, world, meter):
        if self.arm=='A' or len(program)<2 or len(self.nodes)>=MAX_NODES: return
        sig=tuple(y for _,y in problem.validation)
        for n in self.nodes.values():
            meter.charge('dedup_check')
            if n.signature==sig and n.status=='TAU': return
        meter.charge('store_node',1+len(program))
        i=f'n{self.next_id:03d}'; self.next_id+=1
        prims=self.primitive_deps(program)
        n=Node(i,program,problem.validation,tuple(p for p in program if p not in PRIMS),{p:world.versions[p] for p in sorted(prims)},evidence={x:True for x,_ in problem.validation},last_audit=self.tick,context=self.epoch)
        self.nodes[i]=n
        self.log('promote',node=i,program=list(program),lower=n.q)
    def solve(self, problem:Problem, world:World, limit:int, learn=True):
        meter=Meter(limit); solution=None
        try:
            symbols=self.prepare(world,meter)
            for length in (1,2,3):
                for prog in product(symbols, repeat=length):
                    meter.charge('candidate')
                    if self.matches(prog,problem.train,world,meter,'train_case') and self.matches(prog,problem.validation,world,meter,'validation_case'):
                        solution=prog
                        if learn: self.promote(prog,problem,world,meter)
                        return solution,meter
        except Exhausted:
            self.log('budget_exhausted')
        return solution,meter
    def snapshot(self):
        return {'arm':self.arm,'epoch':self.epoch,'tick':self.tick,'next_id':self.next_id,'nodes':[asdict(n) for n in self.nodes.values()]}
    @classmethod
    def restore(cls, state):
        a=cls(state['arm']); a.epoch=state['epoch']; a.tick=state['tick']; a.next_id=state['next_id']
        for obj in state['nodes']:
            v=dict(obj); v['program']=tuple(v['program']); v['spec']=tuple(tuple(x) for x in v['spec']); v['deps']=tuple(v['deps']); v['evidence']={int(k):val for k,val in v['evidence'].items()}
            a.nodes[v['id']]=Node(**v)
        return a
