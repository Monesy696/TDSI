"""Isolated query selection and membership execution from a pinned C24 summary."""
import hashlib
import json
import sqlite3
import sys


def predict(stats, rule, p):
    x, g = p
    bucket = stats.get(str(x), {})
    n = bucket.get(str(g), [0])[0]
    if rule == "present":
        return n > 0
    if rule == "mono":
        return n > 0 and len(bucket) == 1
    assert rule == "dominant"
    return n > 0 and n == max(z[0] for z in bucket.values())


def sql_predictions(stats, menu):
    db = sqlite3.connect(":memory:")
    tick = 0
    def step():
        nonlocal tick
        tick += 1
        return 0
    db.set_progress_handler(step, 100)
    db.executescript("CREATE TABLE s(x INT,g INT,n INT,PRIMARY KEY(x,g));"
                     "CREATE TABLE q(i INTEGER PRIMARY KEY,x INT,g INT);")
    db.executemany("INSERT INTO s VALUES(?,?,?)",
                   [(int(x), int(g), v[0]) for x, b in stats.items() for g, v in b.items()])
    db.executemany("INSERT INTO q VALUES(?,?,?)", [(i, *p) for i, p in enumerate(menu)])
    rows = db.execute("""WITH agg AS
        (SELECT x, count(*) k, max(n) m FROM s GROUP BY x)
        SELECT COALESCE(s.n>0,0), COALESCE(s.n>0 AND agg.k=1,0),
               COALESCE(s.n>0 AND agg.m=s.n,0)
        FROM q LEFT JOIN s USING(x,g) LEFT JOIN agg ON agg.x=q.x ORDER BY i
        """).fetchall()
    return [list(map(bool, r)) for r in rows], tick


def main():
    a = json.loads(sys.stdin.readline())
    raw = open("/snapshot.json", "rb").read()
    assert hashlib.sha256(raw).hexdigest() == a["sha"]
    s = json.loads(raw)
    if a["phase"] == "apply":
        win = s["winner"]
        res = dict(values=[None if win is None else predict(s["stats"], win, p)
                          for p in a["goals"]], checks=len(a["goals"]) if win else 0)
    else:
        assert a["phase"] == "learn"
        menu = a["menu"]
        choices = s["live"]
        arm = s["arm"]
        db_ticks = 0
        if not choices or arm == "fixed":
            chosen = menu[0]
            vals = [predict(s["stats"], r, chosen) for r in choices]
            checks = len(vals)
        else:
            if arm == "sql":
                grid, db_ticks = sql_predictions(s["stats"], menu)
                schema = ["present", "mono", "dominant"]
                cols = [schema.index(r) for r in choices]
                grid = [[p[i] for i in cols] for p in grid]
                checks = 3 * len(menu)
                key = lambda row: max(row.count(True), row.count(False))
                idx = min(range(len(menu)), key=lambda i: key(grid[i]))
            else:
                assert arm == "object"
                grid = [[predict(s["stats"], r, p) for r in choices] for p in menu]
                checks = len(choices) * len(menu)
                score = lambda row: row.count(True) * row.count(False)
                idx = max(range(len(menu)), key=lambda i: score(grid[i]))
            chosen, vals = menu[idx], grid[idx]
        print(json.dumps(dict(ask=chosen)), flush=True)
        ans = json.loads(sys.stdin.readline())
        assert set(ans) == {"member"} and type(ans["member"]) is bool
        live = [r for r, v in zip(choices, vals, strict=True) if v == ans["member"]]
        res = dict(pair=chosen, predictions=vals, survivors=live,
                   checks=checks, vm_ticks_100=db_ticks, winner=live[0] if len(live) == 1 else None)
    print(json.dumps(dict(res, read_bytes=len(raw)), sort_keys=True))


if __name__ == "__main__":
    main()
