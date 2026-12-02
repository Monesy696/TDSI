"""Independent ledger and external contract recomputation."""
import base64
from collections import defaultdict
import gzip
import hashlib
from itertools import permutations
import json
from pathlib import Path
import sys

def dump(o):
    return json.dumps(o,separators=(",",":"),sort_keys=True).encode()
def h(b):
    return hashlib.sha256(b).hexdigest()
def score(path):
    x=json.loads(Path(path).read_bytes())
    source=Path(__file__).resolve().parent.parent/"C24-catalog-transfer"/"data"/"music.json.gz.b64"
    blob=gzip.decompress(base64.b64decode(source.read_bytes()))
    assert h(blob)==x["source"]
    d=json.loads(blob)
    pids=sorted((r[0] for r in d["playlist"]),key=lambda p:h(f"L02-holdout-v1:{p}".encode()))[4:]
    assert x["heldout"]==pids and x["pairs"]==list(map(list,permutations(pids,2)))
    records=defaultdict(dict)
    records["old"]=dict()
    look={code:[al,ge] for code,al,ge in d["track"]}
    authors=dict(d["album"])
    per={}
    for p in pids:
        tracks={t for shelf,t in d["entry"] if shelf==p}
        records["old"][str(p)]=sorted(tracks)
        per[p]={field:set() for field in ("albums","artists","styles")}
        for t in tracks:
            album,style=look[t]
            if album is not None:
                per[p]["albums"].add(album)
                if authors[album] is not None:
                    per[p]["artists"].add(authors[album])
            if style is not None:
                per[p]["styles"].add(style)
    want={}
    for f in ("albums","artists","styles"):
        v=[]; contrast=0
        for p,q in x["pairs"]:
            a,b=per[p][f],per[q][f]
            g=a.intersection(b)
            e=a.difference(b)
            pick=sorted(g if f=="styles" else e)
            contrast+=g!=e
            v.append([len(pick),h(dump(pick))])
        assert contrast>0 and contrast==x["expected"]["contrasts"][f]
        want[f]=v
    assert x["expected"]["ops"]==want and x["expected"]["old"]==records["old"]
    summary={}
    need={"intact":{"albums","artists","styles"},"replay-duplicate":{"albums","artists","styles"},
          "stale":{"albums","artists"},"expired":{"albums","styles"}}
    for w,arms in x["worlds"].items():
        summary[w]={}
        for arm,r in arms.items():
            hist=[]
            role=r["role"]
            def add(row,stage,key):
                assert row["status"]=="ok"
                q=row["records"]; b=dump(q)
                hist.append([row["receipt"],stage,"learn",key,len(q),len(b),h(b)])
            add(role,1,"role")
            old=r["cold"]["message"]["output"]
            assert old["receipt"]==role["receipt"] and old["source"]==x["source"] and old["playlist_slot"]==1
            for k,v in r["prefix"].items(): add(v,1,k)
            links={}
            dup=0
            for p,log in r["event_log"]:
                event=p["records"][0]
                if log["status"]=="duplicate":
                    dup+=1
                    assert not log["records"]
                    continue
                assert log["status"]=="closed"
                add(p,2,event["id"])
                for proposed in log["records"]:
                    k=proposed["key"]
                    early=r["prefix"][k]
                    assert early["receipt"]==proposed["early"] and h(dump(early["records"][0]))==proposed["early_digest"]
                    assert proposed["used_persisted_gap"]==(arm in ("candidate","cut"))
                    late=proposed["response"]
                    add(late,2,"closing:"+k+"+"+event["id"])
                    assert event["port"]==early["records"][0]["port"]==late["records"][0]["port"]
                    assert event["scope"]==early["records"][0]["scope"]==late["records"][0]["scope"]=="v1"
                    assert early["records"][0]["until"]>=event["when"]
                    links[k]=[early["receipt"],late["receipt"]]
            assert dup==(3 if w=="replay-duplicate" else 0)
            assert sorted(hist)==r["meter"] and len(hist)<=12 and sum(m[1]==2 for m in hist)<=8
            obj=r["compiled"]["message"]["output"]
            assert obj["old"]==old and set(obj["upper"])==set(links)
            assert all(u[2:4]==links[k] and u[4]==h(dump(old)) for k,u in obj["upper"].items())
            p=r["terminal"]["message"]
            out=p["output"]; effective=need[w]-({"styles"} if arm=="cut" else set())
            assert set(links)==effective
            assert out["old"]==records["old"] and out["ops"]=={k:v if k in effective else None for k,v in want.items()}
            assert p["lower_calls"]==14+len(effective)*364
            summary[w][arm]={"old_correct":14,"new":sorted(effective),"refused_tasks":(3-len(effective))*182,"wrong":0,
                             "paid":len(hist),"wire":sum(m[5] for m in hist),"linked":links,"duplicates":dup,"calls":p["lower_calls"],
                             "db_bytes":r["store_bytes"],"callback_sum":sum(log["callbacks"] for _,log in r["event_log"])}
    wrong=x["wrong_parent"]["message"]
    assert wrong["lower_calls"]==0
    assert all(a is None for a in wrong["output"]["old"].values()) and all(a is None for a in wrong["output"]["ops"].values())
    return {"independent":summary,"contrasts":x["expected"]["contrasts"],"wrong_parent_refused":14+3*182}
if __name__=="__main__":
    a,b=map(score,sys.argv[1:])
    assert a==b
    print(json.dumps(a,indent=2,sort_keys=True))
