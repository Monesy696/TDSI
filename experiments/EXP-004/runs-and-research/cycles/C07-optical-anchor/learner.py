import json
import math
import sys


def fit(xs, ys, penalty=0.0):
    d = len(xs[0])
    a = [[math.fsum(x[i] * x[j] for x in xs) + (penalty if i == j and i else 0)
          for j in range(d)] + [math.fsum(x[i] * y for x, y in zip(xs, ys))]
         for i in range(d)]
    for i in range(d):
        j = max(range(i, d), key=lambda j: abs(a[j][i]))
        a[i], a[j] = a[j], a[i]
        v = a[i][i]
        if abs(v) < 1e-12:
            raise ValueError("rank")
        a[i] = [q / v for q in a[i]]
        for j in range(d):
            if j != i:
                f = a[j][i]
                a[j] = [v - f * w for v, w in zip(a[j], a[i])]
    return [x[-1] for x in a]


def pair(p):
    return tuple(math.radians(x / 5) for x in p)


def g(p):
    a, b = pair(p)
    return [1, math.cos(a-b), math.sin(a-b)]


def raw(p):
    a, b = pair(p)
    return [1] + [fun(t) for t in (a, b, a-b, a+b)
                  for fun in (math.cos, math.sin)]


def phase(cc, ss):
    return math.atan2(math.fsum(ss), math.fsum(cc))


def reuse(p, ph):
    a, b = pair(p)
    return [1, math.cos(a-b-ph)]


d = json.loads(sys.stdin.readline())
src = [fit([g(r[:2]) for r in rows], [r[-1] for r in rows])[1:]
       for rows in d["source"]]
norm = [math.hypot(c, s) for c, s in src]
learned = phase([x[0]/n for x, n in zip(src, norm)], [x[1]/n for x, n in zip(src, norm)])
pooled = phase([x[0] for x in src], [x[1] for x in src])
methods = {"learned": (lambda p: reuse(p, learned), 0),
           "malus": (lambda p: reuse(p, 0), 0),
           "pooled": (lambda p: reuse(p, pooled), 0),
           "free_phase": (g, 0),
           "raw_periodic": (raw, .1)}
xs, ys = [r[:2] for r in d["cal"]], [r[-1] for r in d["cal"]]
out = {}
for key, (f, reg) in methods.items():
    coeff = fit([f(p) for p in xs], ys, reg)
    out[key] = {"coeff": coeff, "pred": [math.fsum(v*w for v, w in zip(coeff, f(p)))
                                       for p in d["predict"]]}
print(json.dumps({"phase": {"learned": learned, "pooled": pooled}, "models": out}, allow_nan=False))
