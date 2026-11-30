"""Independently reconstruct all candidate sets and compare with target SQL."""
import base64
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys
from oracle import oracle

H="3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187"


def seal(v):
    b=json.dumps(v,sort_keys=True,separators=(",",":")).encode()
    return dict(sha=hashlib.sha256(b).hexdigest(),size=len(b))


def evaluate(a,b):
    assert {k:v for k,v in a.items() if k!="physical"}=={k:v for k,v in b.items() if k!="physical"}
    raw=gzip.decompress(base64.b64decode((Path(__file__).parent/"data/music.json.gz.b64").read_bytes()))
    assert hashlib.sha256(raw).hexdigest()==a["projection"]==H
    d=json.loads(raw)
    assert a["ipc"]["processes"]==36 and set(a["worlds"])=={"artist","playlist"}
    truth=oracle(d)
    arts={album:artist for album,artist in d["album"]}; playlists=defaultdict(list)
    for p,t in d["entry"]: playlists[t].append(p)
    expected={k:defaultdict(lambda:defaultdict(list)) for k in ("artist","playlist")}
    for tid,alb,g in d["track"]:
        expected["artist"][arts[alb]][g].append(alb)
        for p in playlists[tid]:
            expected["playlist"][p][g].append(alb)
    report={}
    for role,w in a["worlds"].items():
        order=sorted((i for (i,) in d[role]),key=lambda i:hashlib.sha256(("C24:"+role+":"+str(i)).encode()).hexdigest())
        count=16 if role=="artist" else 10
        assert w["groups"]==[order[:2],order[2:4],order[4:4+count]]
        gs=[g for g, in d["genre"]]
        qs=[(i,g) for i in order[4:4+count] for g in gs]
        assert list(map(tuple,w["goals"]))==qs
        tg=truth[role]
        assert w["actual"]==[q in tg for q in qs]
        stats={str(e):{str(g):[len(items),len(set(items))] for g,items in t.items()} for e,t in expected[role].items()}
        schema={k:set() for k in ("present","two-tracks","two-albums","mono","dominant","absent")}
        for e in order:
            table=expected[role].get(e,{})
            magnitude=max((len(v) for v in table.values()),default=0)
            for g in gs:
                its=table.get(g,[])
                if its: schema["present"].add((e,g))
                if len(its)>=2: schema["two-tracks"].add((e,g))
                if len(set(its))>=2: schema["two-albums"].add((e,g))
                if its and len(table)==1: schema["mono"].add((e,g))
                if its and len(its)==magnitude: schema["dominant"].add((e,g))
                if not its: schema["absent"].add((e,g))
        assert tg==schema["present" if role=="artist" else "dominant"]
        result={}
        for arm,t in w["arms"].items():
            built=t["build"]; denied=arm=="denied"
            base={} if denied else stats
            assert built["stats"]==base and built["tests"]==0
            begin=0 if denied else sum(len(v) for v in d.values())
            assert built["charged"]==begin and t["charged"]==[begin,begin+50,begin+100]
            assert t["source"]==seal({} if denied else d) and built["read_bytes"]==t["source"]["size"]
            costs=Counter(bytes_read=built["read_bytes"],bytes_written=t["source"]["size"])
            ck=[]; pool=[]; obs=[]; rule=None
            for ep,s in enumerate(t["stages"]):
                op=dict(stats=base,winner=rule); hist=dict(op,arm=arm,obs=obs)
                assert seal(op)==s["runtime"] and seal(hist)==s["history"]
                vals=[None if rule is None else q in schema[rule] for q in qs]
                n=0 if rule is None else len(qs)
                assert s["application"]==dict(output=vals,tests=n,read_bytes=s["runtime"]["size"])
                costs["tests"]+=n
                costs["bytes_read"]+=s["runtime"]["size"]
                costs["bytes_written"]+=s["runtime"]["size"]+s["history"]["size"]
                marks=["refuse" if v is None else "exact" if v==(q in tg) else "wrong"
                       for v,q in zip(vals,qs,strict=True)]
                assert marks==s["marks"]
                c=Counter(marks); c.update({"true_positives":sum(v is True and q in tg for v,q in zip(vals,qs)),
                                             "false_positives":sum(v is True and q not in tg for v,q in zip(vals,qs)),
                                             "true_negatives":sum(v is False and q not in tg for v,q in zip(vals,qs)),
                                             "false_negatives":sum(v is False and q in tg for v,q in zip(vals,qs))})
                ck.append(dict(c))
                if ep<2:
                    given=[[e,g,(e,g) in tg] for e in order[2*ep:2*ep+2] for g in gs]
                    assert s["labels"]==given and not set((e,g) for e,g,v in given).intersection(qs)
                    obs+=given
                    n=0; options=[]
                    for candidate,st in (schema.items() if not denied else []):
                        for e,g,v in obs:
                            n+=1
                            if ((e,g) in st)!=v: break
                        else: options.append(candidate)
                    rule=options[0] if len(options)==1 else None
                    assert s["fit"]==dict(pool=options,winner=rule,tests=n,read_bytes=s["history"]["size"])
                    pool.append(options)
                    costs["tests"]+=n; costs["bytes_read"]+=s["history"]["size"]
            costs.update(built["build"])
            if arm=="indexed":
                assert costs["row_loops"]==len(d["track"])+len(d["album" if role=="artist" else "entry"])
            assert (costs["vm_ticks_100"]>0)==(arm=="sql")
            result[arm]=dict(checkpoints=ck,pool=pool,cost=dict(costs),evidence_units=begin+100)
        assert result["indexed"]["checkpoints"]==result["sql"]["checkpoints"]
        assert result["indexed"]["pool"]==result["sql"]["pool"]
        report[role]=dict(positives=sum(w["actual"]),negatives=len(qs)-sum(w["actual"]),methods=result)
    return dict(report=report,physical=[a["physical"],b["physical"]],ipc=a["ipc"],replayed=True,independent_human_confirmation=False)


if __name__=="__main__":
    print(json.dumps(evaluate(*(json.load(open(p)) for p in sys.argv[1:])),sort_keys=True,indent=2))
