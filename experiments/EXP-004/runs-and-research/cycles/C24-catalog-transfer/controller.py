import base64
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
from oracle import oracle

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso
iso.HERE=HERE
ARMS=("indexed","sql","denied")
IPC=dict(processes=0,to_child=0,from_child=0)
DATA="3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187"
def enc(v):
    return json.dumps(v,sort_keys=True,separators=(",",":")).encode()


def write(p,s):
    raw=enc(s)
    p.write_bytes(raw)
    return dict(sha=hashlib.sha256(raw).hexdigest(),size=len(raw))


def one(a,doc=None):
    outputs=[]
    def answer(msg):
        IPC["from_child"]+=len(enc(msg))+1
        outputs.append(msg)
    IPC["processes"]+=1
    IPC["to_child"]+=len(enc(a))+1
    iso.child(a,answer,doc)
    assert len(outputs)==1
    return outputs[0]


def run():
    ts=time.monotonic()
    blob=gzip.decompress(base64.b64decode((HERE/"data/music.json.gz.b64").read_bytes()))
    assert hashlib.sha256(blob).hexdigest()==DATA
    d=json.loads(blob)
    assert set(d)=={"artist","album","track","genre","playlist","entry"}
    assert all(type(x) is int for rows in d.values() for row in rows for x in row)
    truth=oracle(d)
    out={}
    for role,probe_n in (("artist",16),("playlist",10)):
        ids=sorted((x[0] for x in d[role]),key=lambda i:hashlib.sha256(f"C24:{role}:{i}".encode()).digest())
        g=[v[0] for v in d["genre"]]
        groups=[ids[:2],ids[2:4],ids[4:4+probe_n]]
        goals=[(i,j) for i in groups[2] for j in g]
        arms={}
        for arm in ARMS:
            st=dict(obs=[],winner=None,arm=arm); tally=[]
            with tempfile.TemporaryDirectory(prefix="c24-") as w:
                p,o=Path(w)/"h.json",Path(w)/"o.json"
                data=write(p,{} if arm=="denied" else d)
                built=one(dict(phase="build",sha=data["sha"],arm=arm,role=role),p)
                assert built["read_bytes"]==data["size"]
                c=built["charged"]; credits=[c]
                assert c==(0 if arm=="denied" else 12883)
                st["stats"]=built["stats"]
                for ep in range(3):
                    h=write(p,st)
                    op=write(o,{k:st[k] for k in ("stats","winner")})
                    final=one(dict(phase="apply",sha=op["sha"],goals=goals),o)
                    marks=["refuse" if v is None else "exact" if v==(j in truth[role]) else "wrong"
                           for j,v in zip(goals,final["output"],strict=True)]
                    stage=dict(history=h,runtime=op,application=final,marks=marks)
                    if ep<2:
                        batch=[[i,j,(i,j) in truth[role]] for i in groups[ep] for j in g]
                        assert len(batch)==50
                        c+=len(batch);credits.append(c)
                        assert c<=12983
                        fit=one(dict(phase="learn",sha=h["sha"],labels=batch),p)
                        st.update(obs=st["obs"]+batch,winner=fit["winner"])
                        stage.update(labels=batch,fit=fit)
                    tally.append(stage)
            arms[arm]=dict(stages=tally,build=built,source=data,charged=credits)
        out[role]=dict(groups=groups,goals=goals,actual=[q in truth[role] for q in goals],arms=arms)
    assert IPC["processes"]==36
    p,c=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)
    print(enc(dict(worlds=out,projection=DATA,ipc=IPC,physical=dict(wall_s=time.monotonic()-ts,
        cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,rss_kib=p.ru_maxrss,child_rss_kib=c.ru_maxrss))).decode())


if __name__=="__main__":
    run()
