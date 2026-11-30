"""Recompute from archived source + outputs only; do not import the driver, learner or grader."""
import base64
import csv
from decimal import Decimal
from fractions import Fraction
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys

def enc(s):
    return json.dumps(s,sort_keys=True,separators=(",",":")).encode()
def sha(s):
    return hashlib.sha256(s).hexdigest()
def read_source():
    paths = Path(__file__).resolve().parent/"gap-data"
    raw=gzip.decompress(base64.b64decode(b"".join(f.read_bytes() for f in sorted(paths.glob("*.part*")))))
    assert sha(raw)=="f74275b4a2f4a7c8e3a09a752f9d6e43d1759d78d5cbfdebaaa3e1a6efc68f78"
    p={}
    split={}
    for r in csv.DictReader(io.StringIO(raw.decode()),delimiter="\t"):
        c=r["country"]
        i=sha(("M02-panel:"+c).encode())[:12]
        split[i]=int(sha(("M02-20261130-GAP-v1:"+c).encode())[:8],16)%3
        p[i,r["year"]]=[Decimal(r[x]) for x in ("lifeExp","gdpPercap","pop")]
    return p,split

def audit(raw):
    x=json.loads(Path(raw).read_bytes())
    assert x["terminal_labels_after_all_training"]
    data,split=read_source()
    ready={}
    variants={p:"GL"[1-(int(sha(("EXP004-M02-PROFILE-20261130:"+p).encode())[:2],16)%2)] for p in ("p0","p1","p2","p3","p4","p5")}
    profiles={"p0":2,"p1":5,"p2":7,"p3":3,"p4":6,"p5":4}
    def ratio(reg,key,user):
        i="LGP".index(key[0])
        a,b=map(str,reg[key])
        return Fraction(data[user,b][i])/Fraction(data[user,a][i])-1
    def cmp(reg,m,w,l,r):
        diff=ratio(reg,f"{m}:{w}",l)-ratio(reg,f"{m}:{w}",r)
        return (diff>0)-(diff<0)
    for arm,v in x["arms"].items():
        per=[]
        charged=[]
        learned=set()
        reg={}
        for es,stage in v["epochs"].items():
            e=int(es)
            pub=stage["publication"]["records"]
            want_parent=sha(enc(reg))
            if isinstance(pub[0],dict):
                assert pub[0]=={"e":e,"parent":want_parent,"n":2}
                old=reg.copy()
                for k,a,b in pub[1:]:
                    assert old[k]!=[a,b] and k!="G:7"
                    reg[k]=[a,b]
            else:
                assert len(pub)==24
                reg={k:[a,b] for k,a,b in pub}
            assert len(reg)==24
            staged=[(stage["publication"],"delta" if isinstance(pub[0],dict) else "full","publisher")]
            submit=stage["train"]["messages"][-1]
            assert submit["object"]["reg"]==reg and submit["object"]["cols"]=={"L":2,"G":0,"P":1}
            assert stage["path_digest"]==sha(enc(submit["object"]))
            assert submit["object"]["digest"]==sha(enc(reg))
            bought={}
            declined=[]
            for m in stage["train"]["messages"][:-1]:
                r=m["response"]
                k=m["request"]["key"]
                if r["status"]=="ok":
                    staged.append((r,"learn",k))
                    one,=r["records"]
                    if e>1:
                        p=one["profile"]; l,u=one["pair"]
                        assert split[l]==split[u]==1
                        assert k.startswith(p+":")
                        assert one["label"]==cmp(reg,variants[p],profiles[p],l,u)
                        assert cmp(reg,"L",profiles[p],l,u)!=cmp(reg,"G",profiles[p],l,u)
                        assert submit["object"]["profs"][p]==[profiles[p],variants[p],r["receipt"],sha(enc(reg))]
                        bought[p]=r["receipt"]
                else:
                    assert set(r)=={"status"}
                    declined.append([k,r["status"]])
            learned |= set(bought)
            assert set(submit["object"]["profs"])==learned
            spend=0
            for r,kind,key in staged:
                payload=r["records"]
                wire=enc(payload)
                charged.append([r["receipt"],e,kind,key,len(payload),len(wire),sha(wire)])
                spend+=len(payload)
            assert spend<=26
            out=stage["terminal"]["messages"][-1]["object"]
            assert set(out)==set(stage["expected"])
            right=wrong=reject=stale=old_n=0
            observed={}
            discrimination={}
            for k,pred in out.items():
                typ,k1,k2,k3=k.split(":") if k.startswith("new:") else (None,None,None,None)
                if typ=="new":
                    p,l,r=k1,k2,k3
                    w=profiles[p]
                    assert split[l]==split[r]==2
                    t=cmp(reg,variants[p],w,l,r)
                    discrimination[p]=discrimination.get(p,0)+(cmp(reg,"L",w,l,r)!=cmp(reg,"G",w,l,r))
                    c=observed.setdefault(p,[0,0,0])
                    c[2 if pred is None else 0 if pred==t else 1]+=1
                    if pred is None: reject+=1
                    elif pred==t: right+=1
                    else: wrong+=1
                else:
                    _,m,w,l,tag=k.split(":")
                    assert split[l]==2
                    if int(tag)!=e:
                        stale+=1
                        t=None
                    else:
                        old_n+=1
                        val=ratio(reg,m+":"+w,l)
                        t=[val.numerator,val.denominator]
                    assert pred==t
                assert t==stage["expected"][k]
            assert (old_n,stale)==(72,8)
            assert all(sum(n)==16 and discrimination[p]>0 for p,n in observed.items())
            qualified={p for p,ns in observed.items() if ns==[16,0,0]}
            past={p for p in qualified if int(p[-1])<3 and e==3}
            per.append({"epoch":e,"spend":spend,"paid_teaching":len(staged)-1,"publication":len(pub),
                        "bought":bought,"denials":declined,"old_correct":old_n,"stale_refused":stale,
                        "correct":right,"wrong":wrong,"refused":reject,"profiles":observed,
                        "qualified":sorted(qualified),"retained":sorted(past),"holdout_disagreements":discrimination,
                        "calls_train":submit["trace"]["reuse_calls"],"calls_terminal":stage["terminal"]["messages"][-1]["trace"]})
        assert charged==v["ledger"] and sum(c[4] for c in charged)<=78
        ready[arm]={"epochs":per,"records":sum(c[4] for c in charged),"wire_bytes":sum(c[5] for c in charged)}
    wrong=x["wrong_version_shadow"]["messages"][-1]["object"]
    assert len(wrong)==176 and all(v is None for v in wrong.values())
    return {"arms":ready,"wrong_version_refused":len(wrong)}
if __name__=="__main__":
    a,b=map(audit,sys.argv[1:])
    assert a==b
    print(json.dumps(a,indent=2,sort_keys=True))
