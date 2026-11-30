import base64
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sqlite3
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
PIN="a07f04ce560404332c7d35186a297a2ad0eda09f6398ce6a658a68ee38e37918"
M=["1","7","11"]

def sha(b): return hashlib.sha256(b).hexdigest()
def ident(x): return sha(f"F01:subject:{x}".encode())
def load():
    raw=gzip.decompress(base64.b64decode(b"".join(p.read_bytes() for p in sorted((HERE/"data").glob("projection.b64.*")))))
    assert sha(raw)==PIN
    return json.loads(raw)["tables"]

def perm(r,idx): return [r[0],*[r[i] for i in idx]]
def wr(r): return perm(r,(4,2,1,5,3))
def fr(r): return perm(r,(3,6,4,1,5,2))
def pr(r): return perm(r,(4,2,3,1,5))

def setup(t,m):
    w=t["weather"][m]; p=t["planes"]
    order=sorted(t["flights"][m],key=lambda r:ident(r[0]))
    calibration=order[:128]; terminal=order[128:]
    trips=[]
    if m=="11":
        groups={}
        for r in w: groups.setdefault((r[1],r[3]),[]).append(r)
        for subset in groups.values():
            if len(subset)>1:
                for i,station,utc,wall,*_ in subset:
                    trips.append([-1-i,station,None,None,None,utc,wall])
        assert len(trips)==6
    release=dict(u=[wr(r) for r in w])
    if m!="1": release["v"]=[pr(r) for r in p]
    d=sqlite3.connect(":memory:")
    d.executescript("""CREATE TABLE u(id,o,utc,local,wind,vis);
                      CREATE TABLE v(id,tail,year,make,engines,seats);
                      CREATE TABLE k(id,o,d,tail,c,utc,local);""")
    d.executemany("INSERT INTO u VALUES (?,?,?,?,?,?)",w)
    d.executemany("INSERT INTO v VALUES (?,?,?,?,?,?)",p)
    d.executemany("INSERT INTO k VALUES (?,?,?,?,?,?,?)",order+trips)
    refs=dict(u={},v={})
    for i,ui,vi in d.execute("""SELECT k.id,u.id,v.id FROM k LEFT JOIN u ON k.o=u.o AND k.utc=u.utc
                                LEFT JOIN v ON k.tail=v.tail"""):
        refs["u"][i]=ui; refs["v"][i]=vi
    sums={}
    for j in terminal:
        i=j[0];a,b=(refs[k][i] for k in ("u","v"))
        if a is not None: sums.setdefault(a,set()).update([] if b is None else [b])
    queries=sorted(sums)+[-1]
    return dict(targets=release,fit=list(map(fr,calibration)),apply=list(map(fr,terminal+trips)),
                fits={k:{x[0]:refs[k][x[0]] for x in calibration} for k in release},
                scores={k:[refs[k][x[0]] for x in terminal+trips] for k in release},
                anchors=queries,compound=[sorted(sums.get(a,set())) for a in queries],
                natural=len(terminal),tripwire=len(trips))

def worker(arm,s,state,phase,m,learn,g):
    request=dict(mode=arm,source="s",phase=phase,release=m,restoring=state is not None,
                 targets=s["targets"],rows=s["fit"] if phase=="fit" else s["apply"],
                 learn=learn,anchor=s["anchors"] if phase=="apply" else [])
    if arm=="stale": request.update(stale_target="u",stale_variant=[[4,2],[3,5]])
    if arm=="ordinary" and phase=="apply": request["profile"]=s["fit"]
    receipts=[]
    audit=[]
    verdict=[]
    results=[]
    responses=[]
    def handle(x):
        op=x["op"]
        if op=="ask":
            assert phase=="fit" and x["target"] in learn
            key=(x["target"],x["subject"])
            assert key not in g["seen"] and len(receipts)<2 and g["paid"]<4
            g["seen"].add(key); g["paid"]+=1
            gold=s["fits"][key[0]][key[1]]
            receipts.append(dict(target=key[0],subject=key[1],reference=gold,spent=g["paid"]))
            reply={"reference":gold}
            responses.append(len(iso.encoded(reply)))
            return reply
        if op=="over":
            assert phase=="fit" and x["target"] in learn and x["cost"]==10 and g["paid"]+10>4
            audit.append(dict(cost=10,accepted=False,spent_before=g["paid"],spent_after=g["paid"]))
            return None
        if op=="verdict":
            assert phase=="apply"
            verdict.append("no_feedback")
            return None
        if op in ("out","records"):
            results.append(x)
            return None
        raise RuntimeError(x)
    with tempfile.TemporaryDirectory() as p:
        f=Path(p)/"state.json"
        stamp=None
        if state is not None:
            f.write_bytes(iso.encoded(state))
            stamp=dict(sha=sha(f.read_bytes()),bytes=f.stat().st_size)
        iso.child(request,handle,f if state is not None else None)
    assert len(results)==(1 if phase=="fit" else 2)
    assert verdict==(["no_feedback"] if phase=="apply" else [])
    return dict(result=results,receipts=receipts,verdict=verdict,budget_negative=audit,restore=stamp,
                request_bytes=len(iso.encoded(request)),query_reply_bytes=sum(responses))

def main():
    wall=time.monotonic(); cpu=time.process_time()
    t=load()
    data={m:setup(t,m) for m in M}
    arms={}
    for arm in ("guarded","ordinary"):
        h=dict(paid=0,seen=set())
        state=None
        result={}
        for m,learn in zip(M,[["u"],["v"],[]]):
            s=data[m]
            fit=worker(arm,s,state,"fit",m,learn,h) if learn else None
            if fit is not None: state=fit["result"][-1]["state"]
            app=worker(arm,s,state,"apply",m,[],h)
            result[m]=dict(fit=fit,app=app)
        arms[arm]=dict(month=result,paid=h["paid"])
        if arm=="guarded":
            frozen=state
    assert frozen["fork"]
    g=dict(paid=0,seen=set())
    stale=worker("stale",data["11"],frozen,"apply","11",[],g)
    f=dict(frozen,fork=[dict(b,roots=["0"*64,b["roots"][1]]) for b in frozen["fork"]])
    wrong=worker("guarded",data["11"],f,"apply","11",[],g)
    assert wrong["result"][0]["forks"]=={"u:v":["refuse"]*len(data["11"]["anchors"])}
    u=resource.getrusage(resource.RUSAGE_CHILDREN)
    ref={m:{k:s[k] for k in ("scores","compound","anchors","natural","tripwire")} for m,s in data.items()}
    print(iso.encoded(dict(projection=PIN,references=ref,
        arms=arms,stale=stale,wrong=wrong,physical=dict(wall=time.monotonic()-wall,
        cpu=time.process_time()-cpu,child_cpu=u.ru_utime+u.ru_stime,max_rss=u.ru_maxrss))).decode())

if __name__=="__main__": main()
