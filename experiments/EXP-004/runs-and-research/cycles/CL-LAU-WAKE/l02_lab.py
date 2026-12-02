import base64
import gzip
import hashlib
from itertools import permutations
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

from wake_gate import seed,reopen_and_dispatch,connect,hashrow,enc
HERE=Path(__file__).resolve().parent
C24=HERE.parent/"C24-catalog-transfer"/"data"
sys.path.insert(0,str(HERE.parent/"CL-SHARED-OBSERVATION"))
from broker import Meter
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso

SOURCE=json.loads((C24/"input.json").read_text())["projection_sha"]
ARMS=("candidate","ordinary","rebuild","cut")
WORLDS=("intact","stale","expired","replay-duplicate")
CONTRACTS={"albums":("A","album","difference"),"styles":("B","genre","intersection"),"artists":("C","artist","difference")}

def fixture(world):
    prefixes={k:dict(k=k,port=v[0],field=v[1],scope="v1",until=2 if world=="expired" and k=="artists" else 8)
              for k,v in CONTRACTS.items()}
    events=[dict(id="event:"+k,port=v[0],scope="v2" if world=="stale" and k=="styles" else "v1",when=3)
            for k,v in CONTRACTS.items()]
    rows={(1,"role"):[{"k":"role","slot":1,"scope":"v1","source":SOURCE}]}
    rows.update({(1,k):[r] for k,r in prefixes.items()})
    for k,r in zip(CONTRACTS,events):
        rows[2,r["id"]]=[r]
        rows[2,"closing:"+k+"+"+r["id"]]=[{"k":k,"op":CONTRACTS[k][2],"scope":r["scope"],"port":r["port"]}]
    return prefixes,events,rows

def native(catalogue,heldout,pairs):
    c=sqlite3.connect(":memory:")
    c.executescript("""CREATE TABLE playlist_track(p INT,t INT);
     CREATE TABLE track(t INT,a INT,g INT); CREATE TABLE album(a INT,artist INT);""")
    c.executemany("INSERT INTO playlist_track VALUES(?,?)",catalogue["entry"])
    c.executemany("INSERT INTO track VALUES(?,?,?)",catalogue["track"])
    c.executemany("INSERT INTO album VALUES(?,?)",catalogue["album"])
    old={str(p):[r[0] for r in c.execute("SELECT DISTINCT t FROM playlist_track WHERE p=? ORDER BY t",(p,))] for p in heldout}
    out={}
    contrast={}
    for k,(_,field,op) in CONTRACTS.items():
        field={"album":"track.a","genre":"track.g","artist":"album.artist"}[field]
        base=f"SELECT {field} FROM playlist_track JOIN track USING(t) LEFT JOIN album ON album.a=track.a WHERE p=? AND {field} IS NOT NULL"
        take=lambda l,r,t:[x[0] for x in c.execute(base+" "+t+" "+base+" ORDER BY 1",(l,r))]
        actual=[take(a,b,"INTERSECT" if op=="intersection" else "EXCEPT") for a,b in pairs]
        alternative=[take(a,b,"EXCEPT" if op=="intersection" else "INTERSECT") for a,b in pairs]
        contrast[k]=sum(a!=b for a,b in zip(actual,alternative))
        out[k]=[[len(v),hashrow(v)] for v in actual]
    c.close()
    return {"old":old,"ops":out,"contrasts":contrast}

def invoke(job,prior=None):
    t=time.monotonic()
    trace=[]
    iso.child(job,lambda x:trace.append(x),prior)
    assert len(trace)==1 and trace[0]["op"]=="submit"
    return {"message":trace[0],"wall_s":time.monotonic()-t}

def main():
    stamp,cpu=time.monotonic(),time.process_time()
    blob=gzip.decompress(base64.b64decode((C24/"music.json.gz.b64").read_bytes()))
    assert hashlib.sha256(blob).hexdigest()==SOURCE
    native_panel=json.loads(blob)
    order=lambda q:hashlib.sha256(f"L02-holdout-v1:{q}".encode()).hexdigest()
    heldout=sorted((r[0] for r in native_panel["playlist"]),key=order)[4:]
    assert len(heldout)==14
    pairs=list(permutations(heldout,2))
    panel=dict(entry=[[t,p] for p,t in native_panel["entry"]],track=native_panel["track"],album=native_panel["album"])
    result={}
    with tempfile.TemporaryDirectory(prefix="tdsi-l02-") as tmp:
        root=Path(tmp)
        (root/"learner.py").write_bytes((HERE/"l02_worker.py").read_bytes())
        iso.HERE=root
        later={}
        for w in WORLDS:
            prefixes,events,rows=fixture(w)
            result[w]={}
            for arm in ARMS:
                base=f"{w}-{arm}"
                meter=Meter(root/(base+"-meter.db"),{},{},rows,epoch_cap=8,total_cap=12)
                role=meter.release(1,"learn","role")
                first=invoke(dict(mode="cold",binding=role))
                old=first["message"]["output"]
                oldf=root/(base+"-old.json"); oldf.write_text(enc(old))
                bykey={k:meter.release(1,"learn",k) for k in prefixes}
                seed_style="candidate" if arm=="cut" else arm
                store=root/(base+"-handler.db"); seed(store,seed_style,list(bykey.values()))
                if arm=="cut":
                    with connect(store) as db:
                        db.execute("DELETE FROM gaps WHERE k='styles'")
                assert all(r["status"]=="ok" for r in bykey.values())
                meter.advance(2)
                parts=[]
                evlog=[]
                for evt in events:
                    p=meter.release(2,"learn",evt["id"])
                    e,=p["records"]
                    out=reopen_and_dispatch(store,seed_style,e,
                          lambda k:meter.release(2,"learn","closing:"+k+"+"+e["id"]))
                    evlog.append([p,out])
                    for x in out["records"]:
                        assert x["response"]["status"]=="ok"
                        early=bykey[x["key"]]
                        assert early["receipt"]==x["early"] and hashrow(early["records"][0])==x["early_digest"]
                        parts.append([early,x["response"]])
                    if w=="replay-duplicate":
                        dup=reopen_and_dispatch(store,seed_style,e,lambda _: (_ for _ in ()).throw(AssertionError("unexpected charge")))
                        evlog.append([p,dup])
                fit=invoke(dict(mode="compile",source=SOURCE,lineages=parts),oldf)
                built=root/(base+"-compiled.json"); built.write_text(enc(fit["message"]["output"]))
                result[w][arm]=dict(role=role,cold=first,prefix=bykey,event_log=evlog,compiled=fit,meter=meter.statement(),store_bytes=store.stat().st_size)
                later[w,arm]=(built,hashrow(old))
        # All learning workers are gone before assessment and scoring.
        for w,arms in result.items():
            for a,r in arms.items():
                f,expected=later[w,a]
                i=dict(mode="terminal",source=SOURCE,parent=expected,catalogue=panel,heldout=heldout,
                       pairs=pairs,contracts=list(CONTRACTS))
                r["terminal"]=invoke(i,f)
        expected=native(native_panel,heldout,pairs)
        f,h=later["intact","candidate"]
        wrong=invoke(dict(i,parent="0"*64),f)
    print(enc(dict(worlds=result,source=SOURCE,heldout=heldout,pairs=pairs,expected=expected,
                   wrong_parent=wrong,wall_s=time.monotonic()-stamp,host_cpu_s=time.process_time()-cpu,
                   sqlite=sqlite3.sqlite_version)))
if __name__=="__main__":
    main()
