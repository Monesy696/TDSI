"""Public development fixture and independent permutation-table oracle."""
import hashlib
import itertools
import json
import random

N = 9
# a and b deliberately do not commute
TABLE = ((1,2,3,4,5,6,7,8,0), (1,0,2,3,4,5,6,7,8),
         (0,1,3,2,4,6,5,7,8), (0,2,1,4,3,5,6,8,7),
         (8,7,6,5,4,3,2,1,0))
DRIFT = (2,3,4,5,6,7,8,0,1)
OPS = tuple(range(len(TABLE)))
DEPTH = 7

def oracle(word, drift=False):
    values = tuple(range(N))
    for op in word:
        table = DRIFT if drift and op == 0 else TABLE[op]
        values = tuple(table[x] for x in values)
    return values

def fixture(seed):
    rng = random.Random(seed)
    seen = set()
    catalogs = {}
    motifs = [(0,4,2),(1,4,3),(3,0,2),(4,3,4),(2,0,1),(2,2,4)]
    spec = (
        ("discovery", [(2,4,24)], lambda: rng.choice(motifs)+ (rng.choice(OPS),) * rng.randrange(2)),
        ("validation", [(2,4,8)], lambda: tuple(rng.choices(OPS,k=rng.choice((3,4))))),
        ("transfer", [(2,2,4),(4,5,8),(6,7,8)], None),
        ("candidate", [(5,7,10)], lambda: (4,1)+tuple(rng.choices(OPS,k=rng.randrange(3,6)))),
    )
    # Semantic minimum depth is computed by bounded enumeration up to 5.
    # Above 5 the witness sets the upper bound, while absent signatures prove depth >= 6.
    minimum = {}
    for depth in range(1,6):
        for word in itertools.product(OPS,repeat=depth):
            minimum.setdefault(oracle(word),depth)
    for split, tiers, generator in spec:
        pool = []
        for low, high, count in tiers:
            for _ in range(20000):
                if count == 0:
                    break
                if generator:
                    word = generator()
                elif high == 2:
                    word = tuple(rng.choices(OPS,k=2))
                elif high == 5:
                    word = rng.choice(motifs)+(rng.choice(OPS),rng.choice(OPS))
                else:
                    word = rng.choice(motifs)+rng.choice(motifs)+(rng.choice(OPS),)
                truth = oracle(word)
                lower = minimum.get(truth,6)
                if truth in seen or not low <= lower <= high or len(word)>DEPTH:
                    continue
                seen.add(truth)
                digest = hashlib.sha256(bytes(truth)).hexdigest()
                pool.append(dict(id=digest, family=split, tier=low, witness=word, truth=truth,
                                 depth_lower=lower, depth_upper=len(word)))
                count -= 1
            if count:
                raise RuntimeError(f"insufficient fixtures: {split}/{low}")
        catalogs[split] = pool
    return catalogs

def cases(task, seed, count=6):
    keys = random.Random(seed).sample(range(N), N)
    truth = task["truth"]
    return tuple((i,truth[i]) for i in keys[:count])
