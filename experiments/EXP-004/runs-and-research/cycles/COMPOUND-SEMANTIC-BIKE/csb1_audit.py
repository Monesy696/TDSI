"""Recompute all terminal reference results and meter counts without SQLite or runner."""
import csv
from collections import Counter
from datetime import date
from hashlib import sha256
from io import TextIOWrapper
import json
from pathlib import Path
import sys
from zipfile import ZipFile

def main(source,raw):
    x=json.loads(Path(raw).read_bytes())
    assert sha256(Path(source).read_bytes()).hexdigest()==x["source"]
    gold={k:{} for k in ("old-total","early-window","work-share","nonwork-peak")}
    missing=[]
    with ZipFile(source) as z:
        def read(f):
            return list(csv.DictReader(TextIOWrapper(z.open(f),encoding="ascii",newline="")))
        hours={}
        for r in read("hour.csv"):
            if r["dteday"][:4]=="2012" and int(r["hr"]) in (0,1,2):
                hours.setdefault(r["dteday"],{})[int(r["hr"])]=int(r["casual"])+int(r["registered"])
        for r in read("day.csv"):
            d=r["dteday"]
            if d[:4]!="2012":
                continue
            n=int(r["casual"])+int(r["registered"])
            gold["old-total"][d]=n
            obs=hours.get(d,{})
            gold["early-window"][d]=sum(obs.values()) if set(obs)=={0,1,2} else "unknown"
            if gold["early-window"][d]=="unknown":
                missing.append(d)
            m=str(date.fromisoformat(d).month)
            if date.fromisoformat(d).weekday()<5 and int(r["holiday"])==0:
                totals=gold["work-share"].setdefault(m,[0,0])
                totals[0]+=int(r["registered"])
                totals[1]+=n
            else:
                candidate=[d,int(r["casual"])]
                prev=gold["nonwork-peak"].get(m)
                if prev is None or (-candidate[1],candidate[0])<(-prev[1],prev[0]):
                    gold["nonwork-peak"][m]=candidate
    assert x["reference"]==gold
    runs={}
    for a,row in x["outcomes"].items():
        ledger={msg["key"]:1 for msg,rec in row["trace"] if msg["op"]=="buy"}
        assert ledger==row["ledger"] and sum(ledger.values())==row["cost"]<=2
        report={}
        for k,values in row["actual"].items():
            n=Counter()
            for label,got in values.items():
                exp=gold[k][label]
                verdict="refuse" if got=="refuse" else "wrong" if got!=exp else "unknown-correct" if exp=="unknown" else "exact"
                n[verdict]+=1
            assert dict(n)==row["summary"][k]["calls"]
            report[k]=dict(n)
        runs[a]=dict(meter=row["cost"],contracts=report)
    print(json.dumps(dict(missing_dates=sorted(missing),verified_reference_pairs=sum(map(len,gold.values())),arms=runs),
                      sort_keys=True,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])
