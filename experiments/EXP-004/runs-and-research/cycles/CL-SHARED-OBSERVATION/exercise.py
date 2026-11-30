import concurrent.futures as cf
import json
from pathlib import Path
import sqlite3
import tempfile
import time
from broker import Meter

def fixture():
    full, delta, learn = {}, {}, {}
    rows = {i: 10*i for i in range(16)}
    for e in (1,2):
        changes = [[i, rows[i]+e] for i in range((e-1)*3, e*3)]
        rows.update(changes)
        full[e,"publisher"] = [[i,v] for i,v in rows.items()]
        delta[e,"publisher"] = [{"epoch":e,"parent":e-1,"count":len(changes)}, *changes]
        for i in range(12):
            learn[e,str(i)] = [{"key": i, "epoch":e, "signal": (i*i+e)%3}]
    return full, delta, learn

def main():
    start = time.monotonic()
    cpu = time.process_time()
    result = {}
    with tempfile.TemporaryDirectory(prefix="tdsi-meter-") as path:
        for scenario in ("full","delta","contended"):
            db = Path(path)/scenario
            m = Meter(db, *fixture(), epoch_cap=20, total_cap=35)
            calls = []
            def ask(e,k,s,*,interrupt=False):
                return [e,k,s,interrupt,m.release(e,k,s,interrupt=interrupt)]
            if scenario == "full":
                calls += [ask(2,"full","publisher"),ask(1,"learn","99"),ask(1,"full","publisher"),
                          ask(1,"delta","publisher"),ask(1,"learn","0"),ask(1,"learn","0"),ask(1,"learn","1")]
                m.advance(2)
                calls += [ask(1,"learn","1"),ask(2,"full","publisher"),ask(2,"learn","0"),ask(2,"learn","1")]
            elif scenario == "delta":
                calls += [ask(1,"delta","publisher",interrupt=True),ask(1,"delta","publisher"),
                          ask(1,"learn","0"),ask(1,"learn","1")]
                m.advance(2)
                calls += [ask(2,"delta","publisher"),ask(2,"learn","0"),ask(2,"learn","1")]
            else:
                calls += [ask(1,"full","publisher")]
                with cf.ThreadPoolExecutor(max_workers=8) as pool:
                    calls += list(pool.map(lambda i: ask(1,"learn",str(i)), range(8)))
            result[scenario] = {"calls":calls,"statement":m.statement(), "db_bytes":db.stat().st_size}
    print(json.dumps({"diagnostic":result, "sqlite":sqlite3.sqlite_version,"controller_wall_s":time.monotonic()-start,
                      "controller_process_cpu_s":time.process_time()-cpu}, sort_keys=True))

if __name__ == "__main__":
    main()
