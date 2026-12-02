import hashlib
import json
from pathlib import Path
import sys
import time

def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(x):
    return hashlib.sha256(enc(x).encode()).hexdigest()
def emit(obj):
    print(enc(obj),flush=True)

def main():
    clock=time.process_time()
    i=json.loads(sys.stdin.readline())
    mode=i["mode"]
    calls=0
    if mode=="cold":
        r=i["binding"]
        row,=r["records"]
        assert row["k"]=="role" and row["scope"]=="v1"
        old={"contract":"opaque-playlist-members/v1","playlist_slot":row["slot"],"receipt":r["receipt"],"source":row["source"]}
        out=old
    elif mode=="compile":
        lower=json.loads(Path("/snapshot.json").read_text())
        assert lower["source"]==i["source"]
        upper={}
        for e in i["lineages"]:
            early,late=e
            a,=early["records"]
            b,=late["records"]
            assert a["k"]==b["k"] and a["port"]==b["port"] and a["scope"]==b["scope"]=="v1"
            assert a["field"] in ("album","genre","artist") and b["op"] in ("intersection","difference")
            upper[a["k"]]=[a["field"],b["op"],early["receipt"],late["receipt"],digest(lower)]
        out={"old":lower,"upper":upper}
    else:
        state=json.loads(Path("/snapshot.json").read_text())
        lower=state["old"]
        valid=(digest(lower)==i["parent"] and lower["source"]==i["source"])
        shelf={}
        slot=lower["playlist_slot"]
        for r in i["catalogue"]["entry"]:
            shelf.setdefault(r[slot],set()).add(r[1-slot])
        songs={t:(a,g) for t,a,g in i["catalogue"]["track"]}
        makers=dict(i["catalogue"]["album"])
        def invoke(p):
            nonlocal calls
            calls+=1
            return shelf.get(p,set()) if valid else None
        def values(ts,field):
            d=0 if field in ("album","artist") else 1
            subset={songs[t][d] for t in ts if songs[t][d] is not None}
            return {makers[x] for x in subset} if field=="artist" else subset
        old={str(p):sorted(invoke(p)) if valid else None for p in i["heldout"]}
        ops={}
        for key in i["contracts"]:
            q=state["upper"].get(key)
            if not valid or q is None or q[-1]!=digest(lower):
                ops[key]=None
                continue
            field,verb,*_=q
            results=[]
            for left,right in i["pairs"]:
                a,b=values(invoke(left),field), values(invoke(right),field)
                v=sorted(a&b if verb=="intersection" else a-b)
                results.append([len(v),digest(v)])
            ops[key]=results
        out={"old":old,"ops":ops}
    emit({"op":"submit","output":out,"lower_calls":calls,"cpu_s":time.process_time()-clock})
if __name__=="__main__":
    main()
