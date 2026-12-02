"""Independent relational reconstruction: no import of controller, learner, oracle."""
import base64
import collections
import gzip
import hashlib
import json
from pathlib import Path
import sys

ARCHIVE = "6086d3eafbb52032f6c45452e491cbfb7792a2a5c0ece8b15a117f415ebb7f4e"
PROJECTION = "3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187"
NAMES = ("present", "mono", "dominant")


def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()


def seal(o):
    v = canonical(o)
    return {"sha": hashlib.sha256(v).hexdigest(), "size": len(v)}


def source(p, key):
    x = gzip.decompress(base64.b64decode(p.read_bytes()))
    assert hashlib.sha256(x).hexdigest() == key
    return json.loads(x)


def order_key(salt, value):
    return hashlib.sha256(canonical([salt, value])).hexdigest(), value


def audit(a, b):
    assert {k: v for k, v in a.items() if k != "physical"} == {k: v for k, v in b.items() if k != "physical"}
    assert a["archive"] == ARCHIVE and a["projection"] == PROJECTION
    base = Path(__file__).resolve().parent.parent / "C24-catalog-transfer"
    raw = source(base / "data/music.json.gz.b64", PROJECTION)
    old = source(base / "results/primary.json.gz.b64", ARCHIVE)["worlds"]["artist"]
    excluded = sorted(sum(old["groups"], []))
    assert len(excluded) == len(set(excluded)) == 20
    kept = sorted({x for x, in raw["artist"]} - set(excluded), key=lambda x: order_key("C25:new-artist", x))
    genres = [g for g, in raw["genre"]]
    by_album = {album: artist for album, artist in raw["album"]}
    count = collections.defaultdict(collections.Counter)
    rel = collections.defaultdict(set)
    for _, album, genre in raw["track"]:
        artist = by_album[album]
        count[artist][genre] += 1
        rel[artist, genre].add(album)
    present = set(rel)
    mono = {p for p in present if len(count[p[0]]) == 1}
    dominant = {p for p in present if count[p[0]][p[1]] == max(count[p[0]].values())}
    relations = dict(zip(NAMES, (present, mono, dominant), strict=True))
    init_stats = {str(x): {str(g): [n, len(rel[x, g])] for g, n in bins.items()} for x, bins in count.items()}
    assert init_stats == old["arms"]["indexed"]["build"]["stats"] == old["arms"]["sql"]["build"]["stats"]
    assert a["old_pool"] == list(NAMES) == old["arms"]["indexed"]["stages"][1]["fit"]["pool"]
    assert old["arms"]["indexed"]["stages"][1]["fit"]["winner"] is None
    d = a["design"]
    assert seal(d)["sha"] == a["design_sha256"]
    assert d["excluded"] == excluded and d["query_artists"] == kept[40:] and d["terminal_artists"] == kept[:40]
    qs = [[i,g] for i in kept[:40] for g in genres]
    assert qs == d["goals"] and len(qs) == 1000
    probes = sorted(([i,g] for i in kept[40:] for g in genres), key=lambda p: order_key("C25:probe-order", p))
    unanimous = [p for p in probes if len({tuple(p) in r for r in relations.values()}) == 1]
    menus = d["menus"]
    assert menus == {"open": probes[:4000], "agree": unanimous[:4000]}
    assert all(len(set(map(tuple,m))) == 4000 for m in menus.values())
    truth = [tuple(p) in present for p in qs]
    assert truth == a["terminal_truth"]
    metrics = {}
    assert set(a["branches"]) == {"full","agreement","misspecified"}
    for k, arms in a["branches"].items():
        assert set(arms) == {"object", "sql", "fixed"}
        metrics[k] = {}
        menu_key = "agree" if k == "agreement" else "open"
        for arm, trajectory in arms.items():
            live = list(NAMES) if k != "misspecified" else ["mono", "dominant"]
            winner, probed = None, []
            total, by_epoch = collections.Counter(), []
            for ep, row in enumerate(trajectory["epochs"]):
                rt = row["runtime"]
                assert rt == seal(dict(stats=init_stats, winner=winner))
                values = [None if winner is None else tuple(p) in relations[winner] for p in qs]
                reads = row["application"]
                assert reads == dict(values=values, checks=len(qs) if winner else 0, read_bytes=rt["size"])
                total["terminal_checks"] += reads["checks"]
                total["snapshot_read_bytes"] += rt["size"]
                artists = {str(i): collections.Counter() for i in kept[:40]}
                ag = collections.Counter()
                for (x,g), observed, expected in zip(qs, values, truth, strict=True):
                    name = ("refused_pos" if expected else "refused_neg") if observed is None else (
                        ("tp" if expected else "tn") if observed == expected else ("fn" if expected else "fp"))
                    artists[str(x)][name] += 1
                    ag[name] += 1
                by_epoch.append(dict(aggregate=dict(ag), artists={i:dict(v) for i,v in artists.items()}))
                if ep == 2:
                    continue
                m = [p for p in menus[menu_key] if p not in probed]
                def conjectures(p):
                    return [tuple(p) in relations[r] for r in live]
                if arm == "fixed" or not live:
                    chosen, checks = m[0], len(live)
                else:
                    # For binary votes, choose least sum of squared partition sizes.
                    def ambiguity(p):
                        n = sum(conjectures(p))
                        return n*n + (len(live)-n)**2
                    chosen = min(m, key=ambiguity)
                    checks = len(m) * (len(live) if arm == "object" else 3)
                q_ans = tuple(chosen) in present
                surviving = [r for r, z in zip(live, conjectures(chosen), strict=True) if z == q_ans]
                new_winner = surviving[0] if len(surviving) == 1 else None
                ss = seal(dict(arm=arm, stats=init_stats, live=live, winner=winner))
                assert ss == row["learning"]
                observed = row["fit"]
                ticks = observed["vm_ticks_100"]
                assert type(ticks) is int and ((ticks > 0) == (arm == "sql" and bool(live)))
                assert observed == dict(pair=chosen, predictions=conjectures(chosen), survivors=surviving,
                                        checks=checks, vm_ticks_100=ticks, winner=new_winner, read_bytes=ss["size"])
                assert trajectory["ledger"][ep] == dict(pair=chosen, member=q_ans,cumulative=ep+1)
                total["candidate_checks"] += checks
                total["vm_ticks_100"] += ticks
                total["snapshot_read_bytes"] += ss["size"]
                probed.append(chosen)
                live, winner = surviving, new_winner
            assert len(trajectory["epochs"]) == 3 and len(trajectory["ledger"]) == 2
            if k == "agreement":
                assert tuple(live) == NAMES and winner is None
            if k == "misspecified":
                assert "present" not in live
            metrics[k][arm] = dict(epochs=by_epoch, logical_cost=dict(total, observed_labels=2,
                                   snapshot_written_bytes=total["snapshot_read_bytes"]), final_live=live)
        assert arms["object"]["ledger"] == arms["sql"]["ledger"]
    return dict(audited=True, branches=metrics, design_sha256=a["design_sha256"],
                heldout_count_by_class={"positive":sum(truth),"negative":len(truth)-sum(truth)},
                no_outcome_conditioning=True, raw_runtime=[a["physical"],b["physical"]], ipc=a["ipc"])


if __name__ == "__main__":
    with open(sys.argv[1]) as p, open(sys.argv[2]) as q:
        print(json.dumps(audit(json.load(p), json.load(q)), sort_keys=True, indent=2))
