"""Public forecast and two policy paths. The kernel never receives target labels."""
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product

class Limit(Exception):
    pass

class Work:
    """Comparable dated operations, not CPU instruction estimates."""
    def __init__(self, maximum):
        self.maximum, self.count = maximum, {}
    def tick(self, kind):
        if sum(self.count.values()) >= self.maximum:
            raise Limit(kind)
        self.count[kind] = self.count.get(kind, 0) + 1

def span(rows):
    out = {0}
    for v in rows:
        out |= {u ^ v for u in out}
    return out

def public_net(offers, targets, held, live, work):
    """Knowledge rank does not depend on XOR outcomes; certainty and scope do."""
    work.tick("public_model_and_eligibility")
    has_refresh = any(offers[k]["kind"] == "refresh" for k in held)
    same = live or has_refresh
    known = span(offers[k]["vector"] for k in held if offers[k]["kind"] == "witness"
                 and (not offers[k]["dependent"] or same))
    return sum(mask in known and (not dep or same) for mask, dep in targets) - int(not same)

def subset(debut, held, e, menu, offers, stage_left, total_left):
    return sorted(k for k in menu if k not in debut and offers[k]["price"] <= min(stage_left,total_left)
                  and e in offers[k]["stages"])

def sufficient(offers, targets, combo):
    """Cheap public upper bound; this uses neither hidden labels nor event tapes."""
    vectors = span(offers[k]["vector"] for k in combo if offers[k]["kind"]=="witness")
    return any(mask in vectors for mask,_ in targets) or any(offers[k]["kind"]=="refresh" for k in combo)

def structural_index(offers, targets, work):
    comps = []
    for n in (1,2,3):
        for run in combinations(sorted(offers),n):
            work.tick("index_constraint")
            if sufficient(offers,targets,run):
                comps.append(run)
    return tuple(comps)

def effects(offers, targets, held, live, work):
    """Public effects for candidate bundle necessity; one unit per same-size model call."""
    work.tick("public_model_and_eligibility")
    scope=live or any(offers[k]["kind"]=="refresh" for k in held)
    space=span(offers[k]["vector"] for k in held if offers[k]["kind"]=="witness"
               and (scope or not offers[k]["dependent"]))
    return frozenset([0]*scope+[m for m,dep in targets if m in space and (scope or not dep)])

def necessary_increment(offers, targets, held, new, scope, work):
    """Reject strict supersets that inherit an effect to which a receipt contributes nothing."""
    base=set(held)
    proposed=base|set(new)
    full=effects(offers,targets,proposed,scope,work)
    gains=full-effects(offers,targets,base,scope,work)
    if not gains:
        return 0
    for receipt in new:
        work.tick("necessity_constraint")
        if gains <= effects(offers,targets,proposed-{receipt},scope,work):
            return 0
    return len(gains)

def candidate(offers, targets, forecast, epoch, menus, live, held, bought, stage_left,
              total_left, stage_cap, reserve, work, index=None):
    """Returns first action and public diagnostics. Forecast outcomes are (weight, menus, live)."""
    legal=subset(bought,held,epoch,menus,offers,stage_left,total_left)
    initial=index
    if not legal:
        return "wait",dict(scored=0,stopped=False,reserved=False),initial
    chosen=[]
    stopped=False
    try:
        if index is None:
            index=structural_index(offers,targets,work)
        unique=set()
        for comp in index:
            new = tuple(k for k in comp if k not in held)
            if not new or new in unique or any(k in bought for k in new):
                continue
            unique.add(new)
            admissible=set(new).intersection(legal)
            if not admissible:
                continue
            work.tick("combo_constraint")
            cost=sum(offers[k]["price"] for k in new)
            if cost>total_left:
                continue
            gains={k:Fraction() for k in admissible}
            for p,future,scope in forecast:
                # Check an action can truly be first; do not admit it just because a different
                # first action makes the same combination schedulable.
                positions=[[t for t in offers[k]["stages"] if t>=epoch and
                            k in (menus if t==epoch else future[t])]
                           for k in new]
                feasible=set()
                for dates in product(*positions):
                    work.tick("schedule_constraint")
                    daily={t:0 for t in dates}
                    for k,t in zip(new,dates): daily[t]+=offers[k]["price"]
                    if all(c<=(stage_left if t==epoch else stage_cap) for t,c in daily.items()):
                        feasible.update(k for k,t in zip(new,dates) if t==epoch)
                        if feasible==admissible:
                            break
                if feasible:
                    delta=necessary_increment(offers,targets,held,new,scope,work)
                    for k in feasible: gains[k]+=p*max(0,delta)
            for k in sorted(admissible):
                gain=gains[k]
                if gain<=0:
                    continue
                work.tick("action_constraint")
                price=offers[k]["price"]
                deadline=max(offers[k]["stages"])
                immediate=public_net(offers,targets,set(held)|{k},live,work)-public_net(offers,targets,held,live,work)
                chosen.append((gain/cost,gain,-deadline,k, deadline==epoch and immediate==0 and price<=reserve))
    except Limit:
        stopped=True
    picked=sorted(chosen,key=lambda x:(-x[0],-x[1],-x[2],x[3]))
    protected=next((v for v in picked if v[4]),None)
    ordinary=next((v for v in picked if offers[v[3]]["price"]<=total_left-reserve),None)
    take=protected or ordinary
    return (take[3] if take else "wait"),dict(scored=len(chosen),stopped=stopped,reserved=bool(protected),
                                            score=str(take[0]) if take else None),index

def ordinary(offers, targets, forecast, epoch, menus, live, held, bought, stage_left,
             total_left, stage_cap, work, *, end=3, iterative=True):
    """Iterative-deepening nonclairvoyant Bellman; local caches and waiting are legal."""
    fut=tuple((p,tuple(tuple(sorted(m)) for m in menus),scope) for p,menus,scope in forecast)
    assert sum(p for p,_,_ in fut)==1
    answer="wait"
    depth_done=epoch-1
    stopped=False
    for horizon in (range(epoch,end+1) if iterative else (end,)):
        @lru_cache(maxsize=None)
        def dp(t, menu, have, used, day, left, case_ids):
            work.tick("planning_node")
            positions=[fut[j] for j in case_ids]
            weights=sum(p for p,_,_ in positions)
            def avg(out):
                return sum(p*out(scope) for p,_,scope in positions)/weights
            if t==horizon:
                best = avg(lambda scope:public_net(offers,targets,have,scope if horizon==end else live,work))
            else:
                groups={}
                for j in case_ids:
                    groups.setdefault(fut[j][1][t+1],[]).append(j)
                best=sum(sum(fut[j][0] for j in js)/weights*
                         dp(t+1,m,have,used,stage_cap,left,tuple(js))[0]
                         for m,js in sorted(groups.items()))
            move="wait"
            for k in subset(used,have,t,menu,offers,day,left):
                work.tick("action_constraint")
                fee=offers[k]["price"]
                val,_=dp(t,menu,tuple(sorted((*have,k))),tuple(sorted((*used,k))),day-fee,left-fee,case_ids)
                if val>best or (move!="wait" and val==best and k<move):
                    best,move=val,k
            return best,move
        try:
            _,answer=dp(epoch,tuple(sorted(menus)),tuple(sorted(held)),tuple(sorted(bought)),stage_left,total_left,tuple(range(len(fut))))
            depth_done=horizon
        except Limit:
            stopped=True
            break
    return answer,dict(depth=depth_done,stopped=stopped)
