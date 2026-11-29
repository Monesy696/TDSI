"""A small, bounded integer-program language.

Programs contain operator names, never Python source. A macro only changes the
search representation: evaluating it still executes and charges every primitive.
The integer domain is deliberately limited so a search candidate cannot allocate
arbitrarily large integers. The budget measures interpreter work, not CPU FLOPs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from .graph import CapabilityGraph


PRIMITIVES = ("inc", "dec", "double", "neg", "abs", "square")
MAX_MAGNITUDE = 1_000_000


class ExecutionError(ValueError):
    """A program is unknown, malformed, or outside the integer domain."""


class BudgetExceeded(RuntimeError):
    """The next operation would exceed a predeclared work budget."""


@dataclass
class Budget:
    """Count discrete work units without ever exceeding ``limit``.

    A failed charge leaves ``spent`` unchanged. Other controller costs can be
    charged to the same ledger; the unit is an explicitly declared experimental
    proxy, not a wall-clock or FLOP guarantee.
    """

    limit: int
    spent: int = 0

    def __post_init__(self) -> None:
        if type(self.limit) is not int or self.limit < 0:
            raise ValueError("limit must be a non-negative integer")
        if type(self.spent) is not int or not 0 <= self.spent <= self.limit:
            raise ValueError("spent must be an integer within the budget")

    @property
    def remaining(self) -> int:
        return self.limit - self.spent

    def charge(self, n: int = 1) -> None:
        if type(n) is not int or n < 0:
            raise ValueError("a work charge must be a non-negative integer")
        if n > self.remaining:
            raise BudgetExceeded(
                f"requested {n} units, only {self.remaining} remain"
            )
        self.spent += n


def _integer(value: object, label: str) -> int:
    # bool is intentionally rejected despite being a Python int subclass.
    if type(value) is not int:
        raise ExecutionError(f"{label} must be an integer")
    if abs(value) > MAX_MAGNITUDE:
        raise ExecutionError(f"{label} exceeds magnitude {MAX_MAGNITUDE}")
    return value


def execute(
    program: Iterable[str],
    x: int,
    graph: CapabilityGraph | None = None,
    inc_step: int = 1,
    budget: Budget | None = None,
) -> int:
    """Apply a sequence of primitives/macros from left to right.

    ``inc_step`` models an observable change to one primitive implementation;
    it does not change the definition of independently supplied task targets.
    Empty programs are identity functions. Structural expansion does not grant
    trust: the caller must authorize a program before ordinary deployment.
    ``budget=None`` is for explicitly unmetered evaluation by a caller that
    accounts for validation separately.
    """

    value = _integer(x, "input")
    step = _integer(inc_step, "inc_step")
    if isinstance(program, (str, bytes)):
        raise ExecutionError("program must be a sequence of operator names")
    try:
        tokens = tuple(program)
    except TypeError as exc:
        raise ExecutionError("program must be iterable") from exc
    if any(not isinstance(token, str) for token in tokens):
        raise ExecutionError("each operator name must be a string")
    if graph is not None:
        try:
            tokens = tuple(graph.expand(tokens))
        except (KeyError, ValueError, RuntimeError) as exc:
            raise ExecutionError(f"cannot expand program: {exc}") from exc
    if any(token not in PRIMITIVES for token in tokens):
        unknown = next(token for token in tokens if token not in PRIMITIVES)
        raise ExecutionError(f"unknown primitive: {unknown!r}")

    for token in tokens:
        if budget is not None:
            budget.charge()
        if token == "inc":
            value += step
        elif token == "dec":
            value -= 1
        elif token == "double":
            value *= 2
        elif token == "neg":
            value = -value
        elif token == "abs":
            value = abs(value)
        else:  # the token has already been checked against PRIMITIVES
            value *= value
        value = _integer(value, "intermediate result")
    return value
