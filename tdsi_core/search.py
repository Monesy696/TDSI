"""Deterministic bounded program synthesis from visible examples only.

This enumerator is an intentionally modest common proposer for every experiment
arm. It does not learn semantics, access target source, or consult held-out data.
Matching examples produces a hypothesis, not a correctness certificate.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import TYPE_CHECKING, Iterable, Sequence

from .dsl import (
    MAX_MAGNITUDE,
    PRIMITIVES,
    Budget,
    BudgetExceeded,
    ExecutionError,
    execute,
)

if TYPE_CHECKING:
    from .graph import CapabilityGraph


@dataclass(frozen=True)
class SearchResult:
    """A search outcome and the cost it actually consumed.

    ``candidates`` includes every candidate whose unit charge succeeded,
    including identity, overlength programs, and invalid executions.
    ``expanded_length`` is the number of underlying primitive calls in a found
    program, or None when no program was returned. ``exhausted`` specifically
    means the work budget stopped the search, not that the grammar was exhausted.
    """

    program: tuple[str, ...] | None
    candidates: int
    expanded_length: int | None
    exhausted: bool = False
    work_units: int = 0


def _examples(examples: Iterable[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    try:
        pairs = tuple(tuple(pair) for pair in examples)
    except (TypeError, ValueError) as exc:
        raise ValueError("examples must be integer input/output pairs") from exc
    if not pairs:
        raise ValueError("at least one visible example is required")
    if any(
        len(pair) != 2
        or any(type(value) is not int for value in pair)
        or any(abs(value) > MAX_MAGNITUDE for value in pair)
        for pair in pairs
    ):
        raise ValueError("examples must be integer pairs within the DSL domain")
    return pairs


def synthesize(
    examples: Iterable[tuple[int, int]],
    graph: CapabilityGraph | None,
    budget: Budget,
    inc_step: int = 1,
    max_calls: int = 3,
    max_expanded: int = 9,
    allowed_macros: Sequence[str] | None = None,
) -> SearchResult:
    """Return the first candidate consistent with all visible examples.

    Candidates are ordered by number of symbolic calls, then by the published
    primitive order followed by macros ordered by their expanded primitive
    tuples. Context-specific node IDs only break ties between identical
    expansions: renaming otherwise identical archives must not change the
    semantic search order. A candidate with fewer macro calls may execute more
    primitive operations; all are charged. No behavioral signature cache or
    candidate equivalence oracle receives free computation.

    By default only nodes marked ``trusted`` are proposed. An explicit allowlist
    delegates contextual authorization to the controller and permits candidate
    or latent nodes for sandbox exploration, but never suspended nodes. It must
    not be reused as a deployment authorization decision.
    """

    pairs = _examples(examples)
    for name, limit in (("max_calls", max_calls), ("max_expanded", max_expanded)):
        if type(limit) is not int or limit < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    if type(inc_step) is not int or abs(inc_step) > MAX_MAGNITUDE:
        raise ValueError("inc_step must be an integer within the DSL domain")
    start_spent = budget.spent
    nodes = {} if graph is None else graph.nodes
    if allowed_macros is None:
        macro_ids = [
            node_id for node_id, node in nodes.items() if node.status == "trusted"
        ]
    else:
        if isinstance(allowed_macros, (str, bytes)):
            raise ValueError("allowed_macros must be a sequence of node IDs")
        if any(not isinstance(node_id, str) for node_id in allowed_macros):
            raise ValueError("macro IDs must be strings")
        unknown = set(allowed_macros).difference(nodes)
        if unknown:
            raise ValueError(f"unknown allowed macro IDs: {sorted(unknown)}")
        macro_ids = [
            node_id
            for node_id in set(allowed_macros)
            if nodes[node_id].status != "suspended"
        ]
    # Scope/version is part of a node's identity, not a search heuristic. Using
    # hashes as the primary key would give otherwise equal experimental groups
    # different candidate priorities merely because their scope schemas differ.
    # Secondary keys can contain IDs only after primitive expansions are equal.
    if graph is not None:
        macro_ids.sort(key=lambda node_id: (
            graph.expand((node_id,)), tuple(nodes[node_id].program), node_id,
        ))
    symbols = PRIMITIVES + tuple(macro_ids)
    candidates = 0
    for calls in range(max_calls + 1):
        for program in product(symbols, repeat=calls):
            try:
                budget.charge()  # count even pruned candidates
                candidates += 1
                expanded = tuple(program) if graph is None else graph.expand(program)
                if len(expanded) > max_expanded:
                    continue
                matched = True
                for x, expected in pairs:
                    if execute(expanded, x, inc_step=inc_step, budget=budget) != expected:
                        matched = False
                        break
                if matched:
                    return SearchResult(
                        tuple(program), candidates, len(expanded), False,
                        budget.spent - start_spent,
                    )
            except BudgetExceeded:
                return SearchResult(
                    None, candidates, None, True, budget.spent - start_spent
                )
            except (ExecutionError, KeyError, ValueError):
                # Out-of-domain programs are rejected, not substituted with a
                # sentinel result that could accidentally match an example.
                continue
    return SearchResult(None, candidates, None, False, budget.spent - start_spent)
