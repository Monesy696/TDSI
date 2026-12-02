from fractions import Fraction
import base64
import gzip
import hashlib
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
M02=HERE.parent/"CL-SHARED-OBSERVATION"
sys.path.insert(0,str(M02))
from broker import Meter,encode
import authority as source
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso

ARMS = ("candidate","ordinary","no-index","no-reserve")
LOGIC=24000
BYTE_CAP=16384
OBJECT_CAP=192
PARENT="df92f57146269f4b990eda4f015ee9e94673679a04cd2fa65e3a2eb08a0831f8"
TARGETS=[(1,True),(2,True),(4,False),(8,False),(16,False)]
SCOPES={
 "on-time":([((1,1),"on")],"on"),
 "long":([((3,4),"long"),((1,4),"miss")],"long"),
 "absent":([((1,1),"miss")],"miss"),
 "regret":([((2,5),"long"),((3,5),"miss")],"miss"),
 "revoked":([((3,4),"long"),((1,4),"revoked")],"revoked"),
 "same-stage":([((1,1),"same")],"same"),
 "ambiguous":([((1,1),"partial")],"partial")
}

def sha(b):
    return hashlib.sha256(b).hexdigest()
def authentic_snapshot():
    p=M02/"growth-results"
    raw=gzip.decompress(base64.b64decode(b"".join(x.read_bytes() for x in sorted(p.glob("primary.json.gz.b64.part*")))))
    sums=dict(reversed(z.split()) for z in (p/"SHA256SUMS").read_text().splitlines())
    assert sha(raw)==sums["primary.json"]
    lower=json.loads(raw)["arms"]["candidate"]["epochs"]["1"]["train"]["messages"][-1]["object"]
    assert sha(encode(lower).encode())==PARENT
    return lower

def offer(vector,stages,dependent=False,kind="witness",price=1):
    return dict(vector=vector,stages=stages,price=price,kind=kind,dependent=dependent)

def public(world):
    shares,real=SCOPES[world]
    # Profiles are not disclosed: public linear maps describe generic receipt effects only.
    offers={k:offer(v,[1]) for k,v in [("a",32),("i0",4),("i1",8),("i2",16)]}
    offers.update(b=offer(33,[1,2,3],True),c=offer(34,[1,2,3],True),
                  dup=offer(33,[2,3],True),
                  r=offer(0,[3],True,kind="refresh",price=2))
    def release(plan):
        early=["a","i0","i1","i2"]
        if plan=="same": early+=["b","c"]
        paths={"on":(["b","c"],["dup"]), "long":(["b"],["c","dup"]),
               "revoked":(["b"],["r","dup"]), "miss":([],[]),
               "partial":(["b"],["dup"]), "same":([],["dup"])}
        mid,end=paths[plan]
        return [[],sorted(early),sorted(mid),sorted(end)],plan!="revoked"
    scenarios=[(p,*release(label)) for p,label in shares]
    actual,valid=release(real)
    for k in offers:
        seen=sorted({e for _,m,_ in scenarios for e in (1,2,3) if k in m[e]})
        if seen:
            offers[k]["stages"]=seen
    return offers,scenarios,actual,valid

def children(i,path,permit=None):
    calls=[]; start=time.monotonic()
    def handle(m):
        if m["op"]=="buy" and permit:
            r=permit(m["key"]); calls.append(dict(request=m,response=r)); return r
        if m["op"]=="submit":
            calls.append(m); return
        raise RuntimeError("illegal action in this phase")
    iso.child(i,handle,path)
    assert sum(v.get("op")=="submit" for v in calls)==1 and calls[-1]["op"]=="submit"
    return dict(messages=calls,io_request_bytes=len(encode(i).encode()),wall_s=time.monotonic()-start)

def contract_cases(world,part):
    jobs=[[f"old:{c}","old",[c]] for c in part[:12]]
    for m,dep in TARGETS:
        pairs=sorted(combinations(part,2),key=lambda x:sha(encode([world,m,*x]).encode()))[:8]
        jobs += [[f"new:{m}:{j}","new",[m,dep,l,r]] for j,(l,r) in enumerate(pairs)]
    return jobs

def truth(jobs,panel,lower,secret):
    values={}
    for key,typ,p in jobs:
        if typ=="old":
            c=p[0]
            a,b=(Fraction(panel[c][str(y)]["lifeExp"]) for y in lower["reg"]["L:0"])
            val=(b-a)/a
            values[key]=[val.numerator,val.denominator]
            continue
        m,dep,l,r=p
        if dep:
            d,e=map(str,lower["reg"]["G:2"])
            delta=Fraction(panel[l][e]["gdpPercap"])*Fraction(panel[r][d]["gdpPercap"])-Fraction(panel[r][e]["gdpPercap"])*Fraction(panel[l][d]["gdpPercap"])
        else:
            delta=Fraction(panel[l]["1967"]["gdpPercap"])-Fraction(panel[r]["1967"]["gdpPercap"])
        values[key]=((delta>0)-(delta<0)) * (-1 if secret&m else 1)
    return values

def main():
    wall,cpu=time.monotonic(),time.process_time()
    lower=authentic_snapshot()
    panel,parts=source.load_panel()
    output={}
    schedule={}
    with tempfile.TemporaryDirectory(prefix="tdsi-de-main-") as path:
        p=Path(path)
        low_text=(M02/"learner.py").read_text()
        exact_class=low_text.split("class ReusedRatio:",1)[1].split("\ndef train(",1)[0]
        worker=(HERE/"policy_kernel.py").read_text()+"\nclass ReusedRatio:"+exact_class+"\n"+(HERE/"main_worker.py").read_text()
        iso.HERE=p
        (p/"learner.py").write_text(worker)
        files={}
        for w in SCOPES:
            offers,scenarios,actual,valid=public(w)
            secret=int(sha(("D1-opaque-mode:"+w).encode())[:2],16)%64
            schedule[w]=dict(offers=offers,actual=actual,model=scenarios,live=valid)
            output[w]={}
            full={(e,"publisher"):[{"parent":PARENT,"live":valid or e<3,
                                    "scope_version":1 if valid or e<3 else 2}] for e in (1,2,3)}
            for arm in ARMS:
                learn={}
                for e in (1,2,3):
                    for k in actual[e]:
                        row=offers[k]
                        if row["kind"]=="refresh":
                            learn[e,k]=[{"key":k,"parent":PARENT,"release":2},{"validation":"approved-scope-migration"}]
                        else:
                            learn[e,k]=[{"key":k,"bit":(row["vector"]&secret).bit_count()%2,"version":1}]
                meter=Meter(p/(w+"-"+arm+".db"),full,{},learn,epoch_cap=4,total_cap=9)
                state=dict(lower=lower,raw={},work={},known=[],reserve=int(arm in ("candidate","no-index")),left=6,lau={})
                snap=p/(w+"-"+arm+".json")
                snap.write_text(encode(state))
                warm=[]
                for e in (1,2,3):
                    if e>1: meter.advance(e)
                    pub=meter.release(e,"full","publisher")
                    possible=[(Fraction(*q),m,v) for q,m,v in scenarios if m[1:e+1]==actual[1:e+1]]
                    denom=sum(q for q,_,_ in possible)
                    forecast=[([v.numerator,v.denominator],m,live) for q,m,live in possible for v in [q/denom]]
                    i=dict(mode="stage",epoch=e,offers=offers,menu=actual[e],forecast=forecast,targets=TARGETS,
                           logic_cap=LOGIC,byte_cap=BYTE_CAP,object_cap=OBJECT_CAP,arm=arm,publication=pub["records"][0],old_hash=PARENT)
                    t=children(i,snap,lambda k:meter.release(e,"learn",k))
                    snap.write_text(encode(t["messages"][-1]["state"]))
                    assert snap.stat().st_size<=BYTE_CAP
                    warm.append(dict(pub=pub,stage=t,bytes=snap.stat().st_size))
                late=meter.release(3,"learn","a")
                assert late=={"status":"menu"}
                output[w][arm]=dict(warm=warm,ledger=meter.statement(),expired_read=late)
                files[w,arm]=snap
        # Every learner has committed. Terminal source stays host-side; no scored response sent.
        for w in SCOPES:
            offers,_,_,live=public(w)
            secret=int(sha(("D1-opaque-mode:"+w).encode())[:2],16)%64
            jobs=contract_cases(w,parts[0])
            i=dict(mode="terminal",offers=offers,live=live,cases=jobs,panel=source.anonymous(panel,parts[0]))
            expected=truth(jobs,panel,lower,secret)
            for arm in ARMS:
                output[w][arm]["terminal"]=children(i,files[w,arm])
            schedule[w]["truth"]=expected
        io=dict(worlds=output,public=schedule,snapshot_hash=PARENT,sqlite=sqlite3.sqlite_version,
                host_cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-wall,
                worker_sha256=sha(worker.encode()),source_sha256=source.data.SHA)
    print(encode(io))
if __name__=="__main__":
    main()
