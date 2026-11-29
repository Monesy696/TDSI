# TDSI-Core 0.1 implementation contract

Research prototype, not evidence of general intelligence. Pure Python >=3.10;
runtime has no mandatory third-party dependency. All paths below are project relative.

## Core graph API

`tdsi_core/trust.py`: `EvidenceRecord` / `BetaTrust` (or documented equivalent)
with deduplicated evidence IDs, Beta(1,1) posterior, mean, lower credible bound.
Implement stdlib numerical quantile or document conservative alternative accurately.

`tdsi_core/graph.py`:
`CapabilityGraph()`; `add(node_id, program, context='default', metadata=None)`;
`get(node_id)`; `expand(program)` -> tuple of primitive strings;
`invalidate(changed_ids, reason)` -> set of all transitive dependent node IDs;
`to_dict()` / `from_dict()`; cycle/missing-reference checks.
Primitive tokens are exactly: `inc`, `dec`, `double`, `neg`, `abs`, `square`.
Macro nodes reference those tokens or prior graph nodes. `add` returns node.
Graph nodes contain id, program tuple, depth, status (`candidate`, `trusted`,
`latent`, `suspended`), metadata, revision. Node status is not global truth:
per-context evidence/authorization lives in the controller.
Provide immutable definitions or versioned replacement, no silent rewrite.
Root owns runner/controllers and attaches evidence per implementation/context.

`tdsi_core/memory.py`: atomic JSON checkpoint save/load with schema version,
integrity hash, no pickle or executable deserialization; preserve arbitrary
JSON state supplied by caller and graph snapshots.

## Program world and search API

`tdsi_core/dsl.py`: PRIMITIVES constant tuple above;
`execute(program, x, graph=None, inc_step=1, budget=None)` -> integer.
Each actual primitive execution is charged, macros never hide computation.
Values outside magnitude 10**6 raise domain-specific `ExecutionError`.
No Python eval/exec. `program` is tuple[str,...].
`Budget(limit)` with `spent`, `remaining`, `charge(n=1)` and
`BudgetExceeded`. `budget=None` is unmetered evaluation only.

`tdsi_core/search.py`: `synthesize(examples, graph, budget, inc_step=1,
max_calls=3, max_expanded=9, allowed_macros=None)` -> SearchResult.
Result has `program` tuple or None, `candidates` int, and raw expanded length.
Only examples are available: no hidden target program or held-out answers.
Enumerate increasing call count; deterministic primitive ordering;
macros available through graph, constrained by `allowed_macros` if supplied.
Charge one work unit per candidate plus actual primitive ops. Prune invalid
inputs/output blowup; budget stops gracefully. No unmetered signature search.
Check candidate on given examples only, independent validator belongs to root.

Root implements environment task stream, controller, independent validator,
fixed-cost ledger, experiment runner, CLI, seed isolation, results and README.
Agents only edit their assigned paths; don't git commit until root says so.

## Design commitments

Tests are genuine correctness gates: evidence reuse, dependency invalidation,
bounded execution, checkpoint integrity. No claims that a passing test proves TDSI.
Keep a conservative strong baseline: same synthesis and abstraction engine, but
ordinary confidence with global invalidation. Compare to targeted invalidation,
counting controller overhead; don't withhold shift information from baselines.
We will prerecord EXP-001 before first run; report all groups and failed hypotheses.
