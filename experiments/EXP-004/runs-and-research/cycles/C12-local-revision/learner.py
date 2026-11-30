import hashlib
import json
import sys


def reachable(edges, root):
    seen, stack, visits = {root}, [root], 0
    while stack:
        node = stack.pop()
        for target in edges[node]:
            visits += 1
            if target not in seen:
                seen.add(target)
                stack.append(target)
    return sorted(seen), visits


def build(a):
    arm, n = a["arm"], a["n"]
    edges = [[] for _ in range(n)]
    for u, v in a["edges"]:
        assert 0 <= u < v < n and v not in edges[u]
        edges[u].append(v)
    if arm == "support":
        rows = [[int(i == j) for j in range(n)] for i in range(n)]
        units = 0
        for u in reversed(range(n)):
            for v in edges[u]:
                for j in range(n):
                    rows[u][j] += rows[v][j]
                    units += 1
        build_cost = {"count_cell_additions": units}
    else:
        r = [reachable(edges, i) for i in range(n)]
        rows = [rs for rs, _ in r]
        build_cost = {"dfs_arc_visits": sum(c for _, c in r)}
    obj = dict(arm=arm, n=n, version=1, rows=rows)
    if arm in ("local", "full"):
        obj["adjacency"] = edges
    return dict(node=obj, cost=build_cost)


def revise(q, a):
    u, v = a["event"]["remove"]
    n, arm, rows = q["n"], q["arm"], q["rows"]
    assert q["version"] == a["event"]["from_version"] == 1
    assert a["event"]["to_version"] == 2 and 0 <= u < v < n
    # Prefix and suffix must both be measured on the immutable pre-delete view.
    if arm == "support":
        prefix = [row[u] for row in rows]
        suffix = rows[v][:]
        pi = [(i, x) for i, x in enumerate(prefix) if x]
        sj = [(j, y) for j, y in enumerate(suffix) if y]
        for i, x in pi:
            for j, y in sj:
                rows[i][j] -= x*y
                assert rows[i][j] >= 0
        counts = {"count_cone_tests": 2*n, "count_cell_subtract_products": len(pi)*len(sj)}
    elif arm in ("local", "full"):
        affected = list(range(n)) if arm == "full" else [i for i, row in enumerate(rows) if u in row]
        edges = q["adjacency"]
        edges[u].remove(v)
        visits = 0
        for i in affected:
            rows[i], c = reachable(edges, i)
            visits += c
        counts = {"predecessor_membership_checks": n if arm == "local" else 0,
                  "recomputed_rows": len(affected), "dfs_arc_visits": visits}
    elif arm == "refuse":
        q["uncertain"] = [[i for i in range(n) if u in rows[i]], rows[v]]
        counts = {"predecessor_membership_checks": n}
    elif arm == "stale":
        counts = {"repair_ops": 0}
    else:
        raise ValueError(arm)
    q["version"] = 2
    return dict(node=q, cost=counts)


def apply(q, a):
    n = q["n"]
    def lookup(call):
        version, i, j = call
        if version != q["version"] or not (0 <= i < n and 0 <= j < n):
            return "denied"
        if q["arm"] == "refuse" and "uncertain" in q:
            pre, post = q["uncertain"]
            if i in pre and j in post:
                return "unknown"
        return bool(q["rows"][i][j]) if q["arm"] == "support" else j in q["rows"][i]
    return {"answers":[lookup(call) for call in a["calls"]]}


def main():
    a = json.loads(sys.stdin.readline())
    if a["phase"] == "build":
        result = build(a)
    else:
        with open("/snapshot.json","rb") as f:
            b = f.read()
        assert hashlib.sha256(b).hexdigest() == a["sha"]
        q = json.loads(b)
        result = revise(q,a) if a["phase"] == "revise" else apply(q,a)
        result["read_bytes"] = len(b)
    print(json.dumps(result, sort_keys=True, separators=(",",":")))


if __name__ == "__main__":
    main()
