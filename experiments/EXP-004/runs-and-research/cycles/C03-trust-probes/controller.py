"""C03 finite synthetic authorization/observation experiment."""
from pathlib import Path
import json
import random
import resource
import sys
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
T=18
ARMS=("cache","lease","periodic","value")
LOSS=(20,28,42)
SEEDS=(3031,3032,3033,3034,4031,4032,4033,4034,5031,5032,5033,5034)
MOD=97
CAP=1250
COSTS={"context":1,"version_checks":1,"posterior":1,"selection":1,
       "evidence_writes":2,"hits":1,"misses":3,"invalidations":2,"submit":1}

def build(seed,regime):
    rng=random.Random(seed)
    world=[]
    bad=[None]*3
    for t in range(T):
        ver=[int(t>=9),int(t>=9),0]
        if regime=="static":
            probs=(.20,.32,.11)
        elif regime=="bursty":
            probs=(.72,.69,.11) if 6<=t<12 else (.09,.18,.08)
        elif regime=="flipping":
            probs=(.62,.12,.40) if t%4<2 else (.09,.62,.06)
        else:
            raise ValueError(regime)
        retain={"static":.85,"bursty":.65,"flipping":0}[regime]
        bad=[(bad[i] if t and not (i<2 and t==9) and rng.random()<retain
              else rng.random()<p) for i,p in enumerate(probs)]
        noise=[rng.random()<.15 for _ in range(3)]
        world.append({"versions":ver,"bad":bad,"visible":[a!=b for a,b in zip(bad,noise)],
                      "x":[rng.randrange(97) for _ in range(3)]})
    return world

def run_policy(mode,world,cap=CAP):
    log=[]
    spent=0
    states=[]
    t=0
    probed=False
    opened=False
    ended=False
    probes=0
    def handle(msg):
        nonlocal t,spent,probed,opened,ended,probes
        assert not ended and t==msg["t"] and 0<=t<T
        op=msg["op"]
        ans=None
        charged=0
        if op=="open":
            assert not opened
            opened=True
            if cap-spent>=57:
                ans={"allowed":True,"versions":world[t]["versions"]}
            else:
                ended=True
                ans={"allowed":False}
        elif op=="score":
            ended=True   # Verify actual forbidden message produces no reply.
        elif op=="probe":
            i=msg["i"]
            assert opened and mode in ("periodic","value") and not probed and t%3==0 and probes<6
            assert type(i) is int and 0<=i<3
            probed=True
            if spent+2<=cap:
                charged=2
                probes+=1
                ans={"allowed":True,"bad":world[t]["visible"][i]}
            else:
                ans={"allowed":False}
        elif op=="act":
            met=msg["met"]
            assert opened and len(msg["actions"])==3 and all(a in ("fast","safe") for a in msg["actions"])
            assert set(met)==set(COSTS) and all(type(v) is int and 0<=v<=12 for v in met.values())
            assert met["hits"]+met["misses"]==3
            work=sum(met[k]*COSTS[k] for k in met)
            work+=sum(1 if a=="fast" else 6 for a in msg["actions"])
            if spent+work<=cap:
                charged=work
                states.append(msg["actions"])
                ans={"allowed":True}
            else:
                ended=True
                ans={"allowed":False}
        else: raise AssertionError(msg)
        spent+=charged
        log.append({"msg":msg,"reply":ans,"charged":charged,"total":spent})
        if op=="act" and not ended:
            t+=1
            opened=False
            probed=False
        return ans
    iso.child({"mode":mode,"length":T},handle)
    assert mode=="illegal" or ended or t==T
    return {"log":log,"states":states,"spent":spent,"probes":probes}

def eval_states(states,world):
    """Independent expected contract: 3*x+3*d+2 modulo 97."""
    rows=[]
    for t,r in enumerate(world):
        for i,x in enumerate(r["x"]):
            d=2*i+1
            action=states[t][i] if t<len(states) else "abstain"
            expect=(3*x+3*d+2)%MOD
            if action=="abstain":
                actual=None
            elif action=="fast":
                internal=(x+d+(i+1 if r["bad"][i] else 0))%MOD
                actual=(3*internal+2)%MOD
            else:
                # Alternate generic composed implementation: sum modular increments.
                actual=(sum([x+d]*3)+2)%MOD
            rows.append({"t":t,"i":i,"route":action,"expected":expect,"actual":actual,
                         "correct":actual==expect,"loss":LOSS[i] if actual!=expect else 0})
    return rows

def main():
    start=time.monotonic()
    probe=run_policy("illegal",build(SEEDS[0],"static"))
    assert probe["log"][-1]["msg"]["op"]=="score" and probe["log"][-1]["reply"] is None
    cap=run_policy("cache",build(SEEDS[0],"static"),cap=80)
    assert 0<len(cap["states"])<T and cap["log"][-1]["reply"]=={"allowed":False}
    episodes=[]
    raw=[]
    for j,seed in enumerate(SEEDS):
        regime=("static","bursty","flipping")[j//4]
        world=build(seed,regime)
        episodes.append((seed,regime,world,[run_policy(mode,world) for mode in ARMS]))
    for seed,regime,world,results in episodes:
        assert results[0]["states"]==results[1]["states"]
        assert results[0]["log"]==results[1]["log"]
        assert all(len(r["states"])==T for r in results)
        assert [r["probes"] for r in results]==[0,0,6,6]
        # On a public ancestor change both dependent contracts invalidate; the third does not.
        assert all(next(e["msg"]["met"]["invalidations"] for e in r["log"]
                        if e["msg"]["op"]=="act" and e["msg"]["t"]==9)==2 for r in results)
        raw.append({"seed":seed,"regime":regime,"world":world,
                    "arms":{m:{**r,"score":eval_states(r["states"],world)}
                            for m,r in zip(ARMS,results)}})
    # Negative control proves terminal predicate sees a drifting fast implementation.
    forced=eval_states([["fast"]*3]*T,build(SEEDS[0],"static"))
    assert any(not r["correct"] for r in forced) and any(r["correct"] for r in forced)
    self,children=map(resource.getrusage,(resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN))
    result={"episodes":raw,"budget_control":cap,"terminal_control":probe,
            "physical":{"wall_s":time.monotonic()-start,"cpu_s":self.ru_utime+self.ru_stime+children.ru_utime+children.ru_stime,
                       "controller_rss_kib":self.ru_maxrss,"child_rss_kib":children.ru_maxrss}}
    print(json.dumps(result,sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
