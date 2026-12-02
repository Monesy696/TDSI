"""Independent civil-calendar / Python aggregation against archived raw assays."""
import csv
from datetime import date
from collections import defaultdict, Counter
from io import TextIOWrapper
import json
from pathlib import Path
import sys
from zipfile import ZipFile
from hashlib import sha256

def main(source,raw):
    result=json.loads(Path(raw).read_bytes())
    assert sha256(Path(source).read_bytes()).hexdigest()=="b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"
    gold={k:{} for k in ("old-total","old-calendar","weekday-share","weekly-casual","early-month")}
    early=defaultdict(dict); months=defaultdict(list)
    with ZipFile(source) as z:
        def read(f):
            return csv.DictReader(TextIOWrapper(z.open(f),encoding="ascii",newline=""))
        for r in read("hour.csv"):
            if r["yr"]=="1" and 0<=int(r["hr"])<=2:
                early[r["dteday"]][int(r["hr"])]=int(r["casual"])+int(r["registered"])
        for r in read("day.csv"):
            if r["yr"]!="1":
                continue
            k=r["dteday"]; dt=date.fromisoformat(k); day=dt.weekday()
            c,reg=map(int,(r["casual"],r["registered"]))
            valid=int(day<5 and int(r["holiday"])==0)
            gold["old-total"][k]=c+reg
            gold["old-calendar"][k]=valid
            if valid:
                s=gold["weekday-share"].setdefault(str(day+1),[0,0])
                s[0]+=reg; s[1]+=c+reg
            else:
                week=dt.strftime("%G-W%V")
                gold["weekly-casual"][week]=gold["weekly-casual"].get(week,0)+c
            vals=early[k]
            months[k[5:7]].append(sum(vals.values()) if set(vals)=={0,1,2} else "unknown")
    for m,x in months.items():
        gold["early-month"][m]=sum(x) if "unknown" not in x else "unknown"
    assert gold==result["references"]
    abr={}
    for arm,r in result["results"].items():
        led=r["state"]["ledger"]
        assert [entry[0] for entry in led]==[0,1] and sum(l[-1] for l in led)==2
        assert led[-1][1]==r["state"]["trace"][0]["role"]
        checks={}
        for name,ref in gold.items():
            c=Counter()
            given=r["actual"].get(name,{})
            for k,v in ref.items():
                c["refused" if k not in given else "wrong" if given[k]!=v else
                  "unknown-correct" if v=="unknown" else "exact"]+=1
            assert set(given)<=set(ref)
            passed = not (c["refused"] or c["wrong"])
            assert r["checks"][name]["counts"]=={k:v for k,v in c.items() if v}
            assert r["checks"][name]["pass"]==passed
            checks[name]=passed
        lost=sum(not checks[k] for k in ("old-total","old-calendar"))
        gained=sum(checks[k] for k in ("weekday-share","weekly-casual","early-month"))
        assert (r["net"],r["gained"],r["lost"])==(gained-lost,gained,lost)
        abr[arm]={"credits":2,"second":led[-1][1],"gained":gained,"lost":lost}
    print(json.dumps(dict(verified=sum(map(len,gold.values())),months_unknown=sorted(m for m,x in gold["early-month"].items() if x=="unknown"),arms=abr),
          sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
