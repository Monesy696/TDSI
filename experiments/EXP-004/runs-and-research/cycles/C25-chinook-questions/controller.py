"""Run only after the preregistration and this source freeze are published."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
C24 = HERE.parent / "C24-catalog-transfer"
sys.path.insert(0, str(C24))
from oracle import oracle
sys.path.insert(0, str(HERE.parents[1] / "W00" / "gate"))
import run as iso
iso.HERE = HERE
H_C24 = "6086d3eafbb52032f6c45452e491cbfb7792a2a5c0ece8b15a117f415ebb7f4e"
H_PROJ = "3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187"
ARMS = ("object", "sql", "fixed")


def enc(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()


def sha(x):
    return hashlib.sha256(x).hexdigest()


def pinned(path, h):
    raw = gzip.decompress(base64.b64decode(path.read_bytes()))
    assert sha(raw) == h
    return json.loads(raw)


def ordered(a, key):
    return sorted(a, key=lambda x: (sha(enc([key, x])), x))


def scopes(d, archive, stats):
    invalid = {i for group in archive["groups"] for i in group}
    universe = ordered([i for i, in d["artist"] if i not in invalid], "C25:new-artist")
    assert len(universe) == 255
    test, learn = universe[:40], universe[40:]
    genre = [g for g, in d["genre"]]
    goals = [[a, g] for a in test for g in genre]
    pool = ordered([[a, g] for a in learn for g in genre], "C25:probe-order")
    all_open = pool[:4000]
    agree = []
    for p in pool:
        x, g = p; b = stats.get(str(x), {})
        n = b.get(str(g), [0])[0]
        if n == 0 or len(b) == 1:
            agree.append(p)
    closed = agree[:4000]
    assert len(all_open) == len(closed) == 4000
    return dict(excluded=sorted(invalid), query_artists=learn, terminal_artists=test,
                goals=goals, menus={"open": all_open, "agree": closed})


def run():
    ts = time.monotonic()
    proj = pinned(C24 / "data/music.json.gz.b64", H_PROJ)
    archive = pinned(C24 / "results/primary.json.gz.b64", H_C24)["worlds"]["artist"]
    indexed = archive["arms"]["indexed"]; sql = archive["arms"]["sql"]
    prior = indexed["stages"][-2]["fit"]
    assert prior["pool"] == ["present", "mono", "dominant"] and prior["winner"] is None
    stats = indexed["build"]["stats"]
    assert stats == sql["build"]["stats"] and prior["pool"] == sql["stages"][-2]["fit"]["pool"]
    design = scopes(proj, archive, stats)
    # Menu/test definition is computed and sealed before the evaluator reads labels.
    design_hash = sha(enc(design))
    lock = json.loads((HERE/"DESIGN-LOCK.json").read_text())
    assert design_hash == lock["design_sha256"]
    labels = oracle(proj)["artist"]
    ipc = dict(calls=0, tx=0, rx=0)
    def invoke(inp, f, state, allow=None):
        b = enc(state); f.write_bytes(b); inp = dict(inp, sha=sha(b))
        outputs = []; asks = []
        def consume(x):
            ipc["rx"] += len(enc(x)) + 1
            if "ask" in x:
                assert allow is not None and not asks and not outputs and set(x) == {"ask"}
                q = x["ask"]; assert q in allow and type(q) is list and len(q) == 2
                ans = dict(member=tuple(q) in labels)
                asks.append(dict(pair=q, **ans)); ipc["tx"] += len(enc(ans)) + 1
                return ans
            outputs.append(x)
        ipc["calls"] += 1; ipc["tx"] += len(enc(inp)) + 1
        iso.child(inp, consume, f)
        assert len(outputs) == 1 and len(asks) == int(allow is not None)
        assert outputs[0]["read_bytes"] == len(b)
        return outputs[0], asks, dict(sha=sha(b), size=len(b))

    goals = design["goals"]
    out = {}
    for fixture, key, live in (("full", "open", prior["pool"]),
                               ("agreement", "agree", prior["pool"]),
                               ("misspecified", "open", [n for n in prior["pool"] if n != "present"])):
        w = {}
        for arm in ARMS:
            s = dict(arm=arm, stats=stats, live=live, winner=None)
            schedule = []; receipts = []
            with tempfile.TemporaryDirectory(prefix="c25-") as tmp:
                f = Path(tmp) / "snapshot"
                for phase in range(3):
                    a, _, op = invoke(dict(phase="apply", goals=goals), f, dict(stats=stats, winner=s["winner"]))
                    assert len(a["values"]) == len(goals)
                    row = dict(application=a, runtime=op)
                    if phase < 2:
                        menu = [q for q in design["menus"][key] if q not in [r["pair"] for r in receipts]]
                        r, asked, h = invoke(dict(phase="learn", menu=menu), f, s, menu)
                        assert asked[0]["pair"] == r["pair"]
                        receipts.append(dict(asked[0], cumulative=phase+1))
                        row.update(fit=r, learning=h)
                        s = dict(s, live=r["survivors"], winner=r["winner"])
                    schedule.append(row)
            w[arm] = dict(epochs=schedule, ledger=receipts)
        out[fixture] = w
    p, c = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    assert ipc["calls"] == 45
    print(enc(dict(archive=H_C24, projection=H_PROJ, design=design,
                   design_sha256=design_hash, old_pool=prior["pool"], branches=out, ipc=ipc,
                   terminal_truth=[tuple(q) in labels for q in goals],
                   physical=dict(wall_s=time.monotonic()-ts, cpu_s=p.ru_utime+p.ru_stime+c.ru_utime+c.ru_stime,
                                 rss_kib=p.ru_maxrss, child_rss_kib=c.ru_maxrss))).decode())


if __name__ == "__main__":
    run()
