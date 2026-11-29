"""A small synthetic world with a private reference interpreter.

This module belongs to the experiment harness, not to the learner. The learner
receives an opaque task ID and demonstrations only. Evaluation answers are not
passed back to the controller. A primitive implementation change is explicitly
announced to every treatment; it is not a hidden-drift detection experiment.
"""

from dataclasses import dataclass
import hashlib
import json
import random


@dataclass(frozen=True)
class Task:
    task_id: str
    phase: str
    reference: tuple[str, ...]
    demonstrations: tuple[tuple[int, int], ...]
    calibration: tuple[tuple[int, int], ...]
    test: tuple[tuple[int, int], ...]


def oracle(program: tuple[str, ...], value: int) -> int:
    """Independent, fixed specification: inc always means mathematical +1."""
    for symbol in program:
        if symbol == "inc":
            value += 1
        elif symbol == "dec":
            value -= 1
        elif symbol == "double":
            value *= 2
        elif symbol == "neg":
            value = -value
        elif symbol == "abs":
            value = abs(value)
        elif symbol == "square":
            value = value * value
        else:
            raise ValueError(f"Unknown reference symbol: {symbol}")
        if abs(value) > 10**6:
            raise ValueError("Reference output outside benchmark domain")
    return value


BASE = (
    ("abs", "inc"), ("double", "inc"), ("square", "dec"),
    ("neg", "dec"), ("abs", "double"), ("double", "dec"),
    ("square", "double"), ("abs", "dec"),
)
TRANSFER = (
    ("abs", "inc", "double", "inc"),
    ("square", "dec", "double", "inc"),
    ("double", "inc", "double", "inc"),
    ("abs", "double", "double", "dec"),
    ("square", "double", "double", "dec"),
    ("neg", "dec", "double", "dec"),
    ("abs", "dec", "double", "inc"),
    ("square", "dec", "double", "dec"),
)


def task_key(program: tuple[str, ...]) -> str:
    # ID is opaque to the learner. Aliases are reported by behavioral coverage,
    # not counted as independent discoveries simply because IDs differ.
    return hashlib.sha256(json.dumps(program).encode()).hexdigest()[:16]


def make_task(program: tuple[str, ...], phase: str, rng: random.Random) -> Task:
    demo_x = [-3, -1, 0, 2]
    rng.shuffle(demo_x)
    cal_pool = list(range(-24, -8)) + list(range(9, 25))
    test_pool = list(range(-40, -24)) + list(range(25, 41))
    calibration_x = rng.sample(cal_pool, 16)
    test_x = rng.sample(test_pool, 20)
    return Task(
        task_key(program), phase, program,
        tuple((x, oracle(program, x)) for x in demo_x),
        tuple((x, oracle(program, x)) for x in calibration_x),
        tuple((x, oracle(program, x)) for x in test_x),
    )


def task_stream(seed: int, repeats: int = 2) -> list[Task]:
    if repeats < 1:
        raise ValueError("repeats must be positive")
    rng = random.Random(seed)
    out: list[Task] = []
    for phase, programs in (("stable", BASE), ("transfer", TRANSFER),
                            ("changed", BASE + TRANSFER)):
        for _ in range(repeats):
            order = list(programs)
            rng.shuffle(order)
            out.extend(make_task(program, phase, rng) for program in order)
    return out


def probe_tasks(seed: int) -> list[Task]:
    """Probe labels are evaluation-only and never update the learner."""
    rng = random.Random(seed + 1_000_003)
    return [make_task(p, "probe", rng) for p in BASE + TRANSFER]
