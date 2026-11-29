"""Public development tasks; no claim of a sequestered confirmation benchmark."""
import hashlib
import json
import random
from itertools import product
from . import oracle

PRIMITIVES = {
    "scalar": ("add", "mul", "neg", "sq"),
    "pair": ("map_add", "map_mul", "reverse", "sort"),
}

def fingerprint(outputs):
    return hashlib.sha256(json.dumps(outputs, separators=(",", ":")).encode()).hexdigest()

def catalog():
    all_tasks = {}
    for kind, primitives in PRIMITIVES.items():
        inputs = oracle.domain(kind)
        seen = {}
        for length in range(1, 6):
            for program in product(primitives, repeat=length):
                outputs = tuple(oracle.canonical(program, x, kind) for x in inputs)
                # Full finite-domain signatures; only the dataset curator sees them.
                if outputs in seen:
                    continue
                seen[outputs] = program
                identity = fingerprint((kind, outputs))
                all_tasks[identity] = {
                    "id": identity, "kind": kind, "program": program,
                    "depth": length, "inputs": inputs, "outputs": outputs,
                    "family": kind + "-minimal-depth-" + str(length),
                }
    discovery, transfer = [], []
    for kind in PRIMITIVES:
        candidates = [v for v in all_tasks.values() if v["kind"] == kind]
        train = [v for v in candidates if 2 <= v["depth"] <= 3][:24]
        hidden = [v for v in candidates if v["depth"] >= 4][:8]
        if not train or len(hidden) < 2:
            raise RuntimeError("Insufficient semantic development holdouts")
        discovery.extend(train)
        transfer.extend(hidden)
    assert not ({v["id"] for v in discovery} & {v["id"] for v in transfer})
    return discovery, transfer

def examples(task, seed):
    indices = list(range(len(task["inputs"])))
    random.Random(seed).shuffle(indices)
    train = tuple((task["inputs"][i], task["outputs"][i]) for i in indices[:3])
    validation = tuple((task["inputs"][i], task["outputs"][i]) for i in indices[3:7])
    return train, validation

def schedule(tasks, seed, count=100):
    rng = random.Random(seed)
    return [tasks[rng.randrange(len(tasks))] for _ in range(count)]
