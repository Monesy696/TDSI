"""Separate finite-domain evaluator. Never imports learner or its executor."""
from itertools import product

MOD = 11

def domain(kind):
    if kind == "scalar":
        return tuple(range(MOD))
    if kind == "pair":
        return tuple(product(range(MOD), repeat=2))
    raise ValueError(kind)

def canonical(program, x, kind, drift=False):
    # Deliberately a separate interpretation from the learner's branch executor.
    increment = 2 if drift else 1
    scalar = {
        "add": lambda z: (z + increment) % 11,
        "mul": lambda z: (z * 2) % 11,
        "neg": lambda z: (11 - z) % 11,
        "sq": lambda z: pow(z, 2, 11),
    }
    pair = {
        "map_add": lambda z: tuple((v + increment) % 11 for v in z),
        "map_mul": lambda z: tuple((v * 2) % 11 for v in z),
        "reverse": lambda z: z[::-1],
        "sort": lambda z: tuple(sorted(z)),
    }
    value = x if kind == "scalar" else tuple(x)
    functions = scalar if kind == "scalar" else pair
    for symbol in program:
        value = functions[symbol](value)
    return value

def exact(program, inputs, outputs, kind, drift=False):
    if program is None or not inputs or len(inputs) != len(outputs):
        return False, 0
    # Check all supplied inputs, including failures; no short-circuit cost hiding.
    actual = [canonical(program, x, kind, drift) for x in inputs]
    valid = all(a == b for a, b in zip(actual, outputs))
    return valid, len(inputs) * len(program)
