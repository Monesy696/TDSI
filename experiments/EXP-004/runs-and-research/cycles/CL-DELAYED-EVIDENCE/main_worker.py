"""Appended to policy kernel plus exact archived ratio class to form the W00 worker."""
import json
import sys
import time
from pathlib import Path

def enc(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))
def say(x):
    print(enc(x),flush=True)
def ask(key):
    say(dict(op="buy",key=key))
    return json.loads(sys.stdin.readline())

def know(offers, acquired, live):
    gate=live or "r" in acquired
    possible={0:0}
    for k,v in acquired.items():
        row=offers[k]
        if row["kind"]!="witness" or (row["dependent"] and not gate):
            continue
        vv=row["vector"]
        bit=v["bit"]
        for r,x in tuple(possible.items()):
            old=r^vv
            assert old not in possible or possible[old]==x^bit
            possible[old]=x^bit
    return possible,gate

def stage(i,s):
    offers=i["offers"]
    raw = s["raw"]
    audit=[]
    work=Work(i["logic_cap"])
    work.count=dict(s["work"])
    reserve=s["reserve"]
    idx=None if i["arm"] in ("ordinary","no-index") else s["lau"].get("index")
    if idx is not None: idx=tuple(tuple(x) for x in idx)
    prior=s["known"]
    old=i["old_hash"]
    e=i["epoch"]
    assert i["publication"]["parent"]==old # exact held dependency is fixed for all arms
    live=i["publication"]["live"]
    forecast=[(Fraction(*f[0]),[set(m) for m in f[1]],f[2]) for f in i["forecast"]]
    if e!=1 and not any(i["epoch"] in x["stages"] and x["vector"]==32 for x in offers.values()):
        # All early exclusive acquisition windows closed; any unused reserved credit is released.
        reserve=0
    stage_left=3
    while True:
        try:
            work.tick("receipt_reconciliation")
        except Limit:
            audit.append({"event":"logic-cap"})
            break
        held=tuple(raw)
        exact,gate=know(offers,raw,live)
        if i["arm"]=="ordinary":
            key,notes=ordinary(offers,i["targets"],forecast,e,set(i["menu"]),live,held,held,
                               stage_left,s["left"],3,work)
        else:
            key,notes,idx=candidate(offers,i["targets"],forecast,e,set(i["menu"]),live,held,held,
                                    stage_left,s["left"],3,reserve,work,idx)
        audit.append(dict(event="decision",key=key,notes=notes))
        if key=="wait":
            break
        reply=ask(key)
        if reply["status"]!="ok":
            audit.append(dict(event="refused",key=key,status=reply["status"]))
            break
        rows=reply["records"]
        fee=len(rows)
        row=rows[0]
        assert fee==offers[key]["price"] and row["key"]==key
        if offers[key]["kind"]=="refresh":
            assert row["parent"]==old and row["release"]==i["publication"]["scope_version"]
        row["receipt"]=reply["receipt"]
        raw[key]=row
        stage_left-=fee
        s["left"]-=fee
        if notes.get("reserved"):
            reserve-=fee
    exact,gate=know(offers,raw,live)
    missing=[]
    cap_ids=[]
    if i["arm"]!="ordinary" and idx is not None:
        for part in idx:
            present=sorted(set(part)&raw.keys())
            gap=sorted(set(part)-raw.keys())
            if present and gap:
                missing.append({"key":"+".join(part),"paid":present,"gap":gap,"deadline":max(max(offers[g]["stages"]) for g in gap),
                                "future_fee":sum(offers[g]["price"] for g in gap),"scope":old})
                if any(g in i["menu"] for g in gap): cap_ids.append("+".join(part))
    resolved=sorted(k for k,d in i["targets"] if k in exact and (gate or not d))
    costs=len(missing)+len(raw)+1
    try:
        for _ in range(costs): work.tick("persist_and_wake")
    except Limit:
        audit.append({"event":"logic-cap-maintenance"})
        # Safety: do not preserve cache or estimates if its maintenance did not fit.
        missing=[]
        idx=None
    s.update(reserve=reserve,work=work.count,known=resolved)
    s["lau"]=dict(index=idx,partial=missing) if i["arm"] not in ("ordinary","no-index") else {}
    # Lose only expired cache entries before touching any raw records; enforce both caps.
    if len(enc(s).encode())>i["byte_cap"] or len(missing)+len(raw)>i["object_cap"]:
        s["lau"]={}
        audit.append({"event":"cache-evicted"})
    assert len(enc(s).encode())<=i["byte_cap"] and len(raw)<=i["object_cap"]
    return s, dict(decisions=audit,activated=sorted(set(resolved)-set(prior)),wake_candidates=cap_ids,
                   unresolved=len(missing),live=gate,raw_keys=sorted(raw))

def terminal(i,s):
    known,gate=know(i["offers"],s["raw"],i["live"])
    old=ReusedRatio(s["lower"] if gate else None,i["panel"])
    outcomes={}
    for n,kind,p in i["cases"]:
        if kind=="old":
            v=old("L:0",p[0],1)
            outcomes[n]=[v.numerator,v.denominator] if v is not None else None
            continue
        m,dep,l,r=p
        if m not in known or (dep and not gate):
            outcomes[n]=None
        elif dep:
            val=old.compare("G",2,l,r,1)
            outcomes[n]=val * (-1 if known[m] else 1) if val is not None else None
        else:
            a=Fraction(i["panel"][l]["1967"][0]); b=Fraction(i["panel"][r]["1967"][0])
            outcomes[n]=((a>b)-(a<b)) * (-1 if known[m] else 1)
    return outcomes, old.calls

def entry():
    t=time.process_time()
    i=json.loads(sys.stdin.readline())
    s=json.loads(Path("/snapshot.json").read_text())
    if i["mode"]=="terminal":
        a,n=terminal(i,s)
        say(dict(op="submit",answer=a,calls=n,cpu_s=time.process_time()-t))
    else:
        out,trace=stage(i,s)
        say(dict(op="submit",state=out,trace=trace,cpu_s=time.process_time()-t))

if __name__=="__main__":
    entry()
