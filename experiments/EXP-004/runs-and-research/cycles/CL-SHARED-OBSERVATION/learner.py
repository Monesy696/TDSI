"""Frozen learner. Source identities, oracle and terminal correctness never provided."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time

def emit(x):
    print(json.dumps(x,separators=(",",":"),sort_keys=True),flush=True)
def request(msg):
    emit(msg)
    return json.loads(sys.stdin.readline())
def digest(x):
    return hashlib.sha256(json.dumps(x,separators=(",",":"),sort_keys=True).encode()).hexdigest()

def workspace(inp, prior):
    epoch = inp["e"]
    patch = inp["publication"]
    reg = prior["reg"] if prior else {}
    if isinstance(patch[0],dict):
        head, *patch = patch
        assert prior and epoch == prior["epoch"]+1
        assert head == {"e":epoch,"parent":prior["digest"],"n":len(patch)}
    else:
        reg = {}
        assert len(patch)==24 and len({r[0] for r in patch})==24
    if inp["ordinary"]:
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE registry(k TEXT PRIMARY KEY,a INTEGER,b INTEGER)")
        db.executemany("INSERT INTO registry VALUES(?,?,?)", [(k,*v) for k,v in reg.items()])
        db.executemany("""INSERT INTO registry VALUES(?,?,?) ON CONFLICT(k)
                              DO UPDATE SET a=excluded.a,b=excluded.b""", patch)
        reg = {k:[a,b] for k,a,b in db.execute("SELECT * FROM registry")}
        db.close()
    else:
        reg = dict(reg)
        for k,a,b in patch:
            reg[k] = [a,b]
    assert len(reg)==24
    return reg

class ReusedRatio:
    def __init__(self, s, data):
        self.s, self.data = s, data
        self.calls = 0

    def __call__(self, k, c, version):
        self.calls += 1
        if self.s is None or self.s["epoch"] != version:
            return None
        metric = k.split(":")[0]
        i = self.s["cols"][metric]
        a,b = self.s["reg"][k]
        x,y = self.data[c][str(a)][i], self.data[c][str(b)][i]
        return Fraction(y)/Fraction(x)-1

    def compare(self, kind, w, i, j, epoch):
        a,b = (self(f"{kind}:{w}",c,epoch) for c in (i,j))
        return None if a is None or b is None else (a>b)-(a<b)

def train(i, s):
    epoch = i["e"]
    reg = workspace(i,s)
    cols, profs = (dict(s["cols"]),dict(s["profs"])) if s else ({},{})
    trace = []
    if not s:
        for key in ("source:L","source:G"):
            r = request({"op":"teach","key":key})
            assert r["status"]=="ok"
            row, = r["records"]
            assert row["metric"]==key[-1]
            cols[row["metric"]]=row["slot"]
            trace.append(r["receipt"])
        assert len(set(cols.values()))==2
        cols["P"], = set(range(3))-set(cols.values())
    artifact = dict(epoch=epoch,reg=reg,cols=cols,profs=profs,digest=digest(reg),receipt=i["publication_receipt"])
    node = ReusedRatio(artifact,i["panel"])
    questions = []
    if i["invest"]:
        for profile, (window, menu) in i["menu"].items():
            for key,left,right in menu:
                pred = {k:node.compare(k,window,left,right,epoch) for k in ("L","G")}
                if pred["L"]==pred["G"]:
                    continue
                r=request({"op":"teach","key":key})
                questions.append([profile,key,pred,r["status"]])
                if r["status"]=="ok":
                    row,=r["records"]
                    assert row["profile"]==profile and row["pair"]==[left,right]
                    vk, = [k for k,y in pred.items() if y==row["label"]]
                    profs[profile] = [window,vk,r["receipt"],artifact["digest"]]
                break
    return artifact, dict(schema_receipts=trace, questions=questions, reuse_calls=node.calls)

def terminal(i,s):
    node = ReusedRatio(s,i["panel"])
    out = {}
    for key,subject,version in i["old"]:
        v=node(key,subject,version)
        out["old:"+key+":"+subject+":"+str(version)] = [v.numerator,v.denominator] if v is not None else None
    for profile,window,left,right in i["new"]:
        obj=s["profs"].get(profile)
        assert obj is None or obj[0]==window
        out["new:"+profile+":"+left+":"+right]=(
            node.compare(obj[1],obj[0],left,right,i["e"]) if obj else None)
    return out, node.calls

def main():
    cpu=time.process_time()
    i=json.loads(sys.stdin.readline())
    p=Path("/snapshot.json")
    s=json.loads(p.read_text()) if p.exists() else None
    obj,calls = train(i,s) if i["mode"]=="train" else terminal(i,s)
    emit({"op":"submit","object":obj,"trace":calls,"worker_cpu_s":time.process_time()-cpu})
if __name__=="__main__":
    main()
