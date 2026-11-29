# SPDX-FileCopyrightText: 2026 Monesy696
# SPDX-License-Identifier: Apache-2.0

from itertools import product
import json

atoms = {"I": (1, 1), "D": (2, 0), "N": (-1, 0)}
discover = [-2, 0, 2]
gate = [-8, -7, -6, -5, -4, 1, 3, 4]
final = [-3, -1, 5, 6]

def compose(word, library):
    a, b = 1, 0
    for op in word:
        c, d = library[op]
        a, b = c * a, c * b + d
    return a, b

def enumerate_programs(library, depth):
    return {word: compose(word, library)
            for n in range(depth + 1)
            for word in product(library, repeat=n)}

def predict(fn, xs):
    a, b = fn
    return [a * x + b for x in xs]

base = enumerate_programs(atoms, 2)
assert len(base) == 13 and len(set(base.values())) == 11
target = (2, 2)
a = next(f for f in base.values()
         if predict(f, discover) == predict(target, discover))
wins = sum(u == v for u, v in zip(predict(a, gate),
                                  predict(target, gate)))
assert wins == len(gate) == 8
alpha, beta = 1 + wins, 1 + len(gate) - wins
p, q05 = alpha / (alpha + beta), 0.05 ** (1 / alpha)
assert beta == 1 and p >= .90 and q05 >= .70
assert a == (2, 2) and base[("D", "I")] == (2, 1)
assert all(u != v for u, v in zip(predict((2, 1), gate),
                                  predict(target, gate)))
# Save a dormant task before the approval event is consumed.
q = (2 * a[0], 2 * a[1])
assert q == (4, 4) and q not in base.values()
state = {"goal": list(q), "requires": "A", "evidence": [],
         "frontier": ["discover", "gate", "final"]}
checkpoint = json.dumps(state, sort_keys=True)
event = {"id": "A-v1", "unit": "A", "fn": list(a)}

def advance(snapshot, approval):
    if (approval["unit"] != snapshot["requires"] or
            approval["id"] in snapshot["evidence"]):
        return snapshot
    library = {**atoms, approval["unit"]: tuple(approval["fn"])}
    candidates = enumerate_programs(library, 2)
    assert len(candidates) == 21
    assert len(set(candidates.values())) == 18
    goal = tuple(snapshot["goal"])
    f = next(f for f in candidates.values() if f == goal)
    assert predict(f, gate) == predict(goal, gate)
    return {**snapshot, "evidence": [approval["id"]],
            "frontier": [], "final": predict(f, final)}

direct = advance(state, event)
resumed = advance(json.loads(checkpoint), event)
assert direct == resumed == advance(resumed, event)
assert resumed["final"] == [-8, 0, 24, 28]

regen = enumerate_programs(atoms, 3)
del regen[("I", "D")]
a_prime = regen[("D", "I", "I")]
b = base[("D", "I")]
fusion = tuple(x + y for x, y in zip(a_prime, b))
assert a_prime == a and predict(fusion, final) == [-9, -1, 23, 27]
storage = 256 * 192 + 768 * 48 + 2048 * 64 + 64 * 256
assert storage == 228 * 1024 and 10 * storage == 2280 * 1024
assert 21 * 15 * 4 == 1260 and 85 * 15 * 6 == 7650
print(f"p={p:.2f} q05={q05:.4f} families=11->18")
print(resumed["final"], predict(fusion, final), storage)
