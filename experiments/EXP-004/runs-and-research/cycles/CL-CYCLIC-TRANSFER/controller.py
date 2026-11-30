import ast
import base64
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
FROZEN="786bfdd463c7e0255d12e0d6fdd985d04ec64c65"
RAW="73c66aec0ec0e48bcdc25f13b6364520b2095f8098639f10401562afdac587e9"
FIXTURE="1ae94c06818247bdd9e9d4f94a3bfe639a7b931f27c6da783237176e1aa65331"
OLD="42d879c98b8b942cfe1a076c34d2070a178e234262ddaaddfd738c04047fdb88"

def sha(x): return hashlib.sha256(x).hexdigest()

def origin():
    path=HERE.parent/"CL-GIT-PROVENANCE"
    raw=gzip.decompress(base64.b64decode(b"".join(q.read_bytes() for q in
                           sorted((path/"results").glob("primary.b64.*")))))
    assert sha(raw)==RAW
    old=json.loads(raw)
    app=[e for e in old["records"]["candidate"]["trace"] if e["phase"]=="apply"][2]
    obj=app["result"]["old"]
    assert sha(iso.encoded(obj))==OLD
    p=path.relative_to(HERE.parents[4])/"learner.py"
    src=subprocess.check_output(["git","show",f"{FROZEN}:{p}"]).decode()
    ref=next(n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name=="Backend")
    original=ast.get_source_segment(src,ref)
    assert original
    # Class body includes @functools.lru_cache on a method, so import first.
    capsule="import functools\n"+original+"\n\n"+(HERE/"worker.py").read_text()
    return (obj,old["graphs"][2],old["test"][2]["low"],old["gold"][2]["low"],capsule)

def exhaustive(rec):
    nodes=rec["nodes"]
    queries=list(itertools.permutations(nodes,2))
    optional=list(map(tuple,rec["optional"]))
    base=set(map(tuple,rec["stated"]))
    actual=set(map(tuple,rec["real"]))
    assert len(optional)==4 and len(base)==len(actual)-2
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE edge(a,b)")
    profile={q:0 for q in queries}
    realized=None
    sql="""WITH RECURSIVE path(a,b) AS (SELECT a,b FROM edge UNION SELECT path.a,edge.b
        FROM path JOIN edge ON path.b=edge.a) SELECT a,b FROM path WHERE a<>b
        INTERSECT SELECT b,a FROM path WHERE a<>b"""
    for bits in itertools.product((False,True),repeat=len(optional)):
        world=base|{e for e,has in zip(optional,bits) if has}
        db.execute("DELETE FROM edge")
        db.executemany("INSERT INTO edge VALUES(?,?)",sorted(world))
        mutual=set(db.execute(sql))
        for x in mutual: profile[x]+=1
        if world==actual: realized=mutual
    assert realized is not None
    worlds=2**len(optional)
    return queries,["+" if profile[q]==worlds else "?" if profile[q] else "-" for q in queries],            [q in realized for q in queries],sum(profile.values())

def work(path,record,oracle,origin,phase,arm,snapshot):
    old,old_graph,old_queries,old_gold,_=origin
    job={k:record[k] for k in ("nodes","stated","optional")}
    job.update(phase=phase,engine=arm if arm!="wrong" else "reuse",
               adapter="import/static/v1" if arm!="wrong" else "git/ancestry/v1",
               old_graph=old_graph,old_queries=old_queries)
    assert phase!="fit" or arm!="wrong"
    assert not ("real" in job or "counts" in job)
    out=[]
    probes=[]
    stopped=[]
    labels=dict(zip(oracle[0],oracle[1]))
    def handle(m):
        if m["action"]=="ask":
            q=tuple(m["q"])
            assert phase=="fit" and q in labels and len(probes)<5 and all(q!=tuple(x[0]) for x in probes)
            v=labels[q]
            probes.append([q,v])
            return {"status":v}
        if m["action"]=="verdict":
            assert phase=="apply"
            stopped.append("no_feedback")
            return None
        if m["action"]=="out":
            out.append(m)
            return None
        raise RuntimeError(m)
    f=path/"snapshot.json"
    f.write_bytes(iso.encoded(snapshot))
    iso.child(job,handle,f)
    assert len(out)==1 and out[0]["old_actual"]==old_gold
    assert stopped==(["no_feedback"] if phase=="apply" else [])
    return dict(result=out[0],probes=probes,stopped=stopped,
                snapshot_sha=sha(f.read_bytes()),snapshot_bytes=f.stat().st_size,
                payload_bytes=len(iso.encoded(job)),result_bytes=len(iso.encoded(out[0])))

def main():
    clock=time.monotonic()
    parent=time.process_time()
    o=origin()
    raw=(HERE/"data/partial.json").read_bytes()
    assert sha(raw)==FIXTURE
    data=json.loads(raw)
    families=["asyncio","email","importlib"]
    before=time.monotonic()
    truth={f:exhaustive(data[f]) for f in families}
    oracle_wall=time.monotonic()-before
    initial=dict(old=o[0],upper=None)
    result={}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        (path/"learner.py").write_text(o[-1])
        iso.HERE=path
        reusable=None
        for arm in ("reuse","ordinary","closed","wrong"):
            if arm=="wrong":
                assert reusable is not None
                fitted=reusable
                fit=None
            else:
                fit=work(path,data["asyncio"],truth["asyncio"],o,"fit",arm,initial)
                fitted=dict(old=o[0],upper=fit["result"]["upper"])
                if arm=="reuse": reusable=fitted
            apps={f:work(path,data[f],truth[f],o,"apply",arm,fitted) for f in families}
            result[arm]=dict(fit=fit,apps=apps)
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    out=dict(origin=initial,old_reference=o[3],fixture=FIXTURE,capsule_sha=sha(o[-1].encode()),
             truth=truth,result=result,resource=dict(wall=time.monotonic()-clock,
             oracle_wall=oracle_wall,parent_cpu=time.process_time()-parent,
             child_cpu=child.ru_utime+child.ru_stime,child_rss_kib=child.ru_maxrss))
    print(iso.encoded(out).decode())

if __name__=="__main__": main()
