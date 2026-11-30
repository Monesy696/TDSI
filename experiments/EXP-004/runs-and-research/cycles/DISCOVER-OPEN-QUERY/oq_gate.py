"""Assess three fixed dataset contracts using SQLite, with no learner in this gate."""
from hashlib import sha256
import json
import sqlite3
import sys
from pathlib import Path

SOURCE_HASH = "4b964e5395aac739210844c9659cf141f67d507dc39fda0b1cc1d90c4c2f51e3"
# Never place this registry, or its output, into the learner process.
CONTRACTS = {
    "RRSea": ("river", "river-to-river", "river-to-sea", "river-to-sea"),
    "LRSea": ("lake", "lake-to-river", "river-to-sea", "lake-to-sea"),
    "IRSea": ("island", "island-in-river", "river-to-sea", "island-in-sea"),
}

def digest(data):
    return sha256(data).hexdigest()

def split(entity):
    return int(digest(("OQ-EVAL-NONCOUNTRY-v1:" + entity).encode())[:8], 16) % 3

def token(domain, value):
    return digest(("OQ-GATE-v1:" + domain + ":" + value).encode())[:24]

def opaque(data):
    typ = {e: t for t, ids in data["entities"].items() for e in ids}
    ids = {e: token("entity", e) for e in typ}
    types = {t: token("type", t) for t in data["entities"]}
    assert len(set(ids.values())) == len(ids)
    assert len(set(types.values())) == len(types)
    ports = {}
    partition = [[], [], []]
    for rel, rows in data["tables"].items():
        rel_id = token("relation", rel)
        signatures = {(types[typ[a]], types[typ[b]]) for a, b in rows}
        assert len(signatures) == 1
        ports[rel_id] = list(next(iter(signatures)))
        for a, b in rows:
            partition[split(a)].append([rel_id, ids[a], ids[b]])
    for p in partition:
        p.sort()
    return {"ports": ports, "rows": partition[0]}, partition, ids

def evaluate(data):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE edge(rel TEXT, src TEXT, dst TEXT, PRIMARY KEY(rel,src,dst))")
        db.executemany("INSERT INTO edge VALUES (?,?,?)", [(p,a,b) for p,r in data["tables"].items() for a,b in r])
        get = lambda p: db.execute("SELECT src,dst FROM edge WHERE rel=?", (p,))
        records = {}
        for name, (kind, first, second, foil) in CONTRACTS.items():
            sql_pairs = list(db.execute(
                "SELECT DISTINCT a.src,b.dst FROM edge a JOIN edge b ON b.src=a.dst WHERE a.rel=? AND b.rel=? ORDER BY a.src,b.dst", (first, second)))
            # Relational oracle cross-check uses no SQL JOIN and no nomination code.
            py_pairs = sorted({(a,c) for a,b in data["tables"][first] for x,c in data["tables"][second] if b == x})
            assert sql_pairs == py_pairs
            gold, alt = set(sql_pairs), set(get(foil))
            meters = []
            for fold in range(3):
                roots = {x for x in data["entities"][kind] if split(x) == fold}
                g = {(a,b) for a,b in gold if a in roots}
                f = {(a,b) for a,b in alt if a in roots}
                meters.append({"roots": len(roots), "positive_pairs": len(g), "positive_roots": len({a for a,_ in g}),
                               "direct_foil_false_positive": len(f-g), "direct_foil_false_negative": len(g-f),
                               "direct_foil_equal": g == f})
            records[name] = meters
        border = set(get("sea-bordering-recorded"))
    return records, {"original": len(border), "one_way_records": sum((b,a) not in border for a,b in border)}

def main(path):
    raw = Path(path).read_bytes()
    assert digest(raw) == SOURCE_HASH
    data = json.loads(raw)
    view, partitions, ids = opaque(data)
    universe = [{ids[x] for x in ids if split(x)==p} for p in range(3)]
    assert all(not universe[i] & universe[j] for i in range(3) for j in range(i))
    assert all(a in universe[p] for p, rows in enumerate(partitions) for _, a, _ in rows)
    view_bytes = json.dumps(view, sort_keys=True, separators=(",",":")).encode()
    assert all(word.encode() not in view_bytes for word in (*data["tables"], *data["entities"]))
    contract, borders = evaluate(data)
    print(json.dumps({"source_sha": SOURCE_HASH, "opaque_dev_sha": digest(view_bytes),
                      "visible_keys": sorted(view), "rows_by_source_fold": list(map(len, partitions)),
                      "target_token_overlap": {str(p): len(universe[2] & {b for _, _, b in partitions[p]}) for p in (0,1)},
                      "counts": contract, "sea_adjacency": borders, "learning_runs": 0,
                      "passes_prespecified_discrimination": all(
                          folds[0]["positive_roots"] >= 3 and folds[2]["positive_roots"] >= 3 and
                          folds[2]["direct_foil_false_positive"] + folds[2]["direct_foil_false_negative"] >= 3
                          for folds in contract.values())}, indent=2, sort_keys=True))
if __name__ == "__main__":
    main(sys.argv[1])
