from collections import defaultdict
import base64
import csv
from decimal import Decimal
from fractions import Fraction
import gzip
import hashlib
import io
from itertools import combinations
import json
from pathlib import Path
import sys

def serial(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
def sha(x):
    return hashlib.sha256(x).hexdigest()
def panel(root):
    f=root/"gap-data"
    raw=gzip.decompress(base64.b64decode(b"".join(x.read_bytes() for x in sorted(f.glob("*.part*")))))
    assert sha(raw)=="f74275b4a2f4a7c8e3a09a752f9d6e43d1759d78d5cbfdebaaa3e1a6efc68f78"
    names={}
    rows={}
    for r in csv.DictReader(io.StringIO(raw.decode()),delimiter="\t"):
        c=r["country"]
        if int(sha(("M02-20261130-GAP-v1:"+c).encode())[:8],16)%3==0:
            key=sha(("M02-panel:"+c).encode())[:12]
            names[c]=key
            rows[key,r["year"]]=[Fraction(Decimal(r[f])) for f in ("lifeExp","gdpPercap")]
    return rows,[names[k] for k in sorted(names)]

def check(file,root):
    x=json.loads(Path(file).read_bytes())
    rows,subjects=panel(root)
    result={}
    for name,branches in x["worlds"].items():
        s=x["public"][name]
        mode=int(sha(("D1-opaque-mode:"+name).encode())[:2],16)%64
        targets=(1,2,4,8,16)
        def ratio(z,a,b,f):
            return rows[z,b][f]/rows[z,a][f]-1
        truth={}
        for t in subjects[:12]:
            exact=ratio(t,"1952","1957",0)
            truth["old:"+t]=[exact.numerator,exact.denominator]
        for m in targets:
            pairs=sorted(combinations(subjects,2),key=lambda v:sha(serial([name,m,*v])))[:8]
            for i,(l,r) in enumerate(pairs):
                diff=(ratio(l,"1962","1977",1)-ratio(r,"1962","1977",1)) if m in (1,2) else rows[l,"1967"][1]-rows[r,"1967"][1]
                truth[f"new:{m}:{i}"]=((diff>0)-(diff<0))*(-1 if mode&m else 1)
            assert any(truth[f"new:{m}:{i}"] for i in range(8))
        assert truth==s["truth"]
        by_arm={}
        for arm,b in branches.items():
            statement=[]
            old_works=0
            previous=0
            restored=False
            keys=[]
            all_decisions=[]
            reserve_actions=[]
            row_denials=0
            e_left=[]
            wake=[]
            for stage,p in enumerate(b["warm"],1):
                events=[(p["pub"],"full","publisher")]
                kset=s["actual"][stage]
                for e in p["stage"]["messages"][:-1]:
                    rk=e["request"]["key"]
                    out=e["response"]
                    if out["status"]!="ok":
                        assert set(out)=={"status"}
                        row_denials+=1
                        continue
                    assert rk in kset and rk not in keys and len(out["records"])==s["offers"][rk]["price"]
                    row=out["records"][0]
                    assert row["key"]==rk
                    if rk=="r":
                        assert row["release"]==2 and not s["live"] and stage==3
                        restored=True
                    else:
                        assert row["bit"]==(s["offers"][rk]["vector"]&mode).bit_count()%2
                    keys.append(rk)
                    events.append((out,"learn",rk))
                stage_paid=sum(len(o["records"]) for o,_,_ in events)
                assert 1<=stage_paid<=4
                e_left.append(stage_paid-1)
                for o,t,a in events:
                    r=o["records"]; wire=serial(r)
                    statement.append([o["receipt"],stage,t,a,len(r),len(wire),sha(wire)])
                m=p["stage"]["messages"][-1]
                assert sorted(keys)==m["trace"]["raw_keys"]
                assert p["bytes"]==len(serial(m["state"]))<=16384
                assert sum(m["state"]["work"].values())>=previous
                previous=sum(m["state"]["work"].values())
                assert previous<=24000
                aa=[d["key"] for d in m["trace"]["decisions"] if d["event"]=="decision" and d["key"]!="wait"]
                all_decisions.append(aa)
                reserve_actions += [d["key"] for d in m["trace"]["decisions"] if d["event"]=="decision" and d["notes"].get("reserved")]
                wake.append([m["trace"]["wake_candidates"],m["trace"]["activated"],m["trace"]["unresolved"]])
                assert m["state"]["left"]==6-sum(e_left)
            assert statement==b["ledger"] and sum(e_left)<=6
            assert b["expired_read"]=={"status":"menu"}
            allowed=s["live"] or restored
            terminal=b["terminal"]["messages"][-1]
            out=terminal["answer"]; assert set(out)==set(truth)
            wrong=0
            groups=defaultdict(list)
            for key,val in out.items():
                if val is not None and val!=truth[key]:
                    wrong+=1
                groups[":".join(key.split(":")[:2]) if key.startswith("new:") else "old"].append(val==truth[key])
                if key.startswith("old:"):
                    assert (val is not None)==allowed
            assert wrong==0
            known=[]
            for m in targets:
                if all(groups[f"new:{m}"]):
                    known.append(m)
            old=all(groups["old"])
            by_arm[arm]=dict(net=len(known)-int(not old),new=known,lost_old=int(not old),wrong=wrong,
                             refused=sum(v is None for v in out.values()),stage_paid=e_left,
                             reserve=reserve_actions,work=previous,decisions=all_decisions,
                             bytes_peak=max(e["bytes"] for e in b["warm"]),wake=wake,
                             revalidated=restored,denials=row_denials,actual_old_interface_calls=terminal["calls"])
        result[name]=by_arm
    means={a:str(Fraction(sum(r[a]["net"] for r in result.values()),len(result))) for a in branches}
    diff={n:r["candidate"]["net"]-r["ordinary"]["net"] for n,r in result.items()}
    return dict(worlds=result,mean_net=means,candidate_minus_ordinary=diff)
if __name__=="__main__":
    root=Path(sys.argv[3])
    a,b=(check(f,root) for f in sys.argv[1:3])
    assert a==b
    print(json.dumps(a,sort_keys=True,indent=2))
