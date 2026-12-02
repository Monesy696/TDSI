from pathlib import Path
import hashlib
import json
import sys

def serial(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def hl(b):
    return hashlib.sha256(b).hexdigest()
def decode_one(path):
    data=json.loads(Path(path).read_bytes())
    out={}
    for arm,r in data["arms"].items():
        begin=r["prefix_issues"]
        prefix={p["records"][0]["k"]:p for p in begin}
        assert set(prefix)=={"alpha","beta","gamma","omega"}
        events=r["events"]
        assert [e["dispatch"]["status"] for e in events]==["closed","duplicate","closed","closed","closed"]
        assert [e["event"]["id"] for e in events]==["on","on","irrelevant","late","wrong"]
        charges=[]
        def charge(x,e,k):
            raw=serial(x["records"])
            charges.append([x["receipt"],e,"learn",k,len(x["records"]),len(raw),hl(raw)])
        for k,v in prefix.items():
            charge(v,1,k)
        actual=[]
        for e in events:
            row=e["event"]
            if e["dispatch"]["status"]=="closed" and isinstance(e["event_receipt"],int):
                charge({"receipt":e["event_receipt"],"records":[row]},2,row["id"])
            rows=e["dispatch"]["records"]
            assert len(rows)==(2 if row["id"]=="on" and e["dispatch"]["status"]=="closed" else 0)
            for x in rows:
                k=x["key"]
                original=prefix[k]
                assert x["early"]==original["receipt"] and x["early_digest"]==hl(serial(original["records"][0]))
                assert x["used_persisted_gap"]==(arm=="candidate")
                assert x["response"]["status"]=="ok"
                charge(x["response"],2,k+"+on")
                actual.append([k,x["early"],x["response"]["receipt"]])
        assert sorted(charges)==r["statement"] and len(charges)==9
        assert sum(row[4] for row in charges if row[1]==2)==5
        assert [k for k,_,_ in actual]==["alpha","beta"]
        out[arm]={"linked":actual,"total_actual_records":sum(row[4] for row in charges),
                  "callbacks_by_event":[e["dispatch"]["callbacks"] for e in events],
                  "scanned_or_returned_sum":sum(e["dispatch"].get("scanned_or_returned",0) for e in events)}
    return out
if __name__=="__main__":
    a,b=map(decode_one,sys.argv[1:])
    assert a==b
    print(json.dumps(a,sort_keys=True,indent=2))
