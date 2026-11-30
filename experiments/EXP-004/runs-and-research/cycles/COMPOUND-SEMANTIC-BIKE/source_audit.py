"""Source integrity and cross-granularity checks; no learner or task evaluation."""
from collections import Counter, defaultdict
import csv
from datetime import date
from hashlib import sha256
from io import TextIOWrapper
import json
from pathlib import Path
import sys
from zipfile import ZipFile

SOURCE="b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"
KEYS=("casual","registered","cnt")

def check(path):
    payload=Path(path).read_bytes()
    assert len(payload)==279992 and sha256(payload).hexdigest()==SOURCE
    with ZipFile(path) as z:
        assert sorted(z.namelist())==["Readme.txt","day.csv","hour.csv"]
        source={f:list(csv.DictReader(TextIOWrapper(z.open(f),encoding="ascii",newline=""))) for f in ("day.csv","hour.csv")}
        shas={f:sha256(z.read(f)).hexdigest() for f in z.namelist()}
    day, hour=source["day.csv"],source["hour.csv"]
    assert len(day)==731 and len(hour)==17379
    assert len({r["dteday"] for r in day})==len(day)
    assert len({(r["dteday"],r["hr"]) for r in hour})==len(hour)
    sums=defaultdict(Counter)
    n=Counter()
    year={}
    for row in day:
        year.setdefault(row["dteday"][:4],Counter())["days"]+=1
    for row in hour:
        d=row["dteday"]
        year[d[:4]]["hours"]+=1
        n[d]+=1
        for k in KEYS:
            sums[d][k]+=int(row[k])
    assert all(r["dteday"] in n for r in day)
    add_errors={f:sum(int(r["casual"])+int(r["registered"])!=int(r["cnt"]) for r in rows)
                for f,rows in source.items()}
    day_diff={k:sum(sums[r["dteday"]][k]!=int(r[k]) for r in day) for k in KEYS}
    inverted_day_labels={}
    for name,data in source.items():
        wh=Counter()
        for r in data:
            holiday=int(r["holiday"])
            weekday=date.fromisoformat(r["dteday"]).weekday()
            working=(weekday<5 and not holiday)
            wh["calendar_disagreements"]+=int(int(r["workingday"])!=int(working))
            wh["weekday_encoding_disagreements"]+=int(int(r["weekday"])!=(weekday+1)%7)
        inverted_day_labels[name]=dict(wh)
    case_quality={"days_with_missing_clock_rows":sum(v!=24 for v in n.values()),
        "reported_hours_per_day":dict(sorted(Counter(n.values()).items())),
        "duplicate_date_hour_rows":len(hour)-len({(r["dteday"],r["hr"]) for r in hour})}
    holdout={"2011":"source accessibility only; intended development and legal observation domains",
             "2012":"source accessibility only; reserve terminal tasks and budget registration before construction"}
    return {"zip_sha256":SOURCE,"member_sha256":shas,"calendar_scope_by_year":year,
        "additive_count_errors":add_errors,"cross_grain_daily_disagreements":day_diff,
        "civil_calendar_disagreements":inverted_day_labels,"hour_key_scope":case_quality,
        "scope":holdout,"learning_runs":0,"terminal_queries":0}

if __name__=="__main__":
    print(json.dumps(check(sys.argv[1]),sort_keys=True,indent=2))
