import sys,json,unicodedata
from collections import Counter
from spec import CAP,ARMS,wire,corpus
def norm(t):return unicodedata.normalize("NFC",t)
def score(r):
    counters={a:Counter() for a in ARMS}
    modes={}
    fixtures=corpus()
    assert set(fixtures)==set(r["examples"])
    for k,t in r["examples"].items():
        row=fixtures[k];assert t["fixture"]==row
        final=norm("".join(row["chunks"]))
        if row["mode"]=="held":assert final=="prefix/;"+"".join(map(chr,row["official"]))
        for a,z in t["result"].items():
            states=z["log"];s="";invalid=0;first=None;attempt=0;carry=0
            for i,o in enumerate(states):
                assert o["chunk"]==i and o["carry"]<=CAP
                s+=o["emit"];assert o["committed"]==len(s.encode())
                if not final.startswith(s):invalid+=1
                if s and first is None:first=i
                attempt=max(attempt,o.get("attempt",0))
                carry=max(carry,o["carry"])
            assert s.encode().hex()==z["journal"]
            q=states[-1];complete=q["end"] and q["status"]=="ok"
            if a!="unsafe-chunks":
                assert not invalid
                if complete:assert s==final
            if row["mode"]=="version":assert q["status"]=="version"
            if row["mode"]=="scope":assert q["status"]=="scope"
            if row["mode"] in ("held","late") and a in ("saved-certified","ordinary-icu"):assert complete and first==0
            if row["mode"]=="cap" and a!="unsafe-chunks":assert q["status"]=="cap" and attempt>CAP
            x=dict(exact=int(complete and s==final),wrong=int(complete and s!=final),
              refused=int(not complete),bad_prefix_cases=int(bool(invalid)),
              early_emit_cases=int(first is not None and first<len(row["chunks"])),
              bytes_emitted_early=sum(len(o["emit"].encode()) for o in states if not o["end"]))
            counters[a].update(x)
            modes.setdefault(row["mode"],{}).setdefault(a,Counter()).update(x)
            modes[row["mode"]][a]["max_carry"]=max(carry,modes[row["mode"]][a]["max_carry"])
            modes[row["mode"]][a]["max_attempt"]=max(attempt,modes[row["mode"]][a]["max_attempt"])
    return dict(overall=counters,by_mode=modes,ordinary_explanation=counters["ordinary-icu"]==counters["saved-certified"])
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(wire(score(json.load(f))).decode())
