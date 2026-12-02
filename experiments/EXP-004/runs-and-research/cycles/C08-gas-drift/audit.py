"""Recompute metrics from original archive and emitted actions; no model import."""
from pathlib import Path
import hashlib
import json
from statistics import mean
import sys
from zipfile import ZipFile

a,b=[json.loads(Path(p).read_text()) for p in sys.argv[1:3]]
for x in (a,b): del x["physical"]
assert a==b
assert a["negative_replay"]=="duplicate plan rejected"
rows={}
with ZipFile(sys.argv[3]) as z:
    for n in range(1,11):
        rows[n]=[]
        for l in z.read(f"batch{n}.dat").splitlines():
            head=l.split(maxsplit=1)[0]
            k,x=head.split(b";")
            rows[n].append((int(k),float(x)))
support={k:[] for k in range(1,7)}
for n in range(1,8):
    for k,x in rows[n]:
        support[k].append(x)
ranges={k:[min(v),max(v)] for k,v in support.items()}
total={}
for n in range(8,11):
    size=len(rows[n])
    tr=a["trace"]["blocks"][str(n)]
    p=tr["pred"]
    assert tr["check"]["uniform"]==sorted(range(size),key=lambda i:hashlib.sha256(f"c08-v1:{n}:{i}".encode()).digest())[:32]
    supported=[ranges[k][0]<=x<=ranges[k][1] for k,x in rows[n]]
    errors=[int(s)!=k for s,(k,x) in zip(p,rows[n],strict=True)]
    m=a["metrics"][str(n)]
    assert (m["n"],m["base_wrong"],m["support"],m["base_support_wrong"])==(size,sum(errors),sum(supported),sum(s and e for s,e in zip(supported,errors)))
    for arm, seq in tr["check"].items():
        assert len(seq)==len(set(seq))==32 and all(0<=i<size for i in seq)
        for budget in (8,32):
            chk=set(seq[:budget]); eligible=[i for i in range(size) if i not in chk]
            wrong=sum(errors[i] for i in eligible)
            s_auto=sum(supported[i] for i in eligible)
            s_wrong=sum(supported[i] and errors[i] for i in eligible)
            assert m["policies"][arm][str(budget)]==dict(caught=sum(errors)-wrong,
                    unchecked_wrong=wrong,auto=len(eligible),support_unchecked_wrong=s_wrong,support_auto=s_auto)
            total.setdefault(f"{arm}:{budget}",[]).append((wrong/len(eligible),s_wrong/s_auto))
print(json.dumps(dict(status="pass",logical_replay=True, macro={k:{"unchecked_rate":mean(x[0] for x in v),
             "support_rate":mean(x[1] for x in v)} for k,v in total.items()}),sort_keys=True,indent=2))
