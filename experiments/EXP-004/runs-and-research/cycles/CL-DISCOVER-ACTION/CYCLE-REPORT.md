# CL-DISCOVER-ACTION D01 · Evidence sometimes unlocks a safe action, sometimes buys nothing

2026-11-30 UTC. Frozen on PR #7 before the initial or replay run: `c58473d943d3408875549da5c6a7b7d8f6c8195f` (tree `3d3f85062558efa8744492966a683b7e07f5b20d`, main `bd67a53b3eca75a4d50f5beb33e3b66115c4f3fe`). Same three Y01 static graph fixtures and no package edits. This time package-pair labels are not the output: each arm generates candidate edge cuts, and an independent actuator either cuts it in a shadow graph or withholds it. Must retain the exact package-root outward-reachable set in every still-possible graph and remove at least one unordered mutual-dependency pair. All branches use a shared ceiling of three credits, two possible evidence purchases and one actual action. The evaluation enumerates 16 allowed completions per package, not independent software instances. Actual reference masks from the pinned graphs reported separately.

| Package | Policy | Valid actions / 16 | Total pair reductions over 16 | Paid observations | Actual graph reduction / paid observations |
| --- | --- | ---: | ---: | ---: | ---: |
| asyncio | Reserve only | 16 | 368 | 0 | 23 / 0 |
| asyncio | Fixed order | 16 | 368 | 32 | 23 / 2 |
| asyncio | One-step value | 16 | 368 | 0 | 23 / 0 |
| asyncio | Exact ordinary two-step | 16 | 368 | 0 | 23 / 0 |
| email | Reserve only | 0 | 0 | 0 | 0 / 0 |
| email | Fixed order | 0 | 0 | 32 | 0 / 2 |
| email | One-step value | 16 | 632 | 32 | 36 / 2 |
| email | Exact ordinary two-step | 16 | 632 | 32 | 36 / 2 |
| importlib | Reserve only | 16 | 176 | 0 | 11 / 0 |
| importlib | Fixed order | 16 | 460 | 32 | 45 / 2 |
| importlib | One-step value | 16 | 608 | 24 | 45 / 2 |
| importlib | Exact ordinary two-step | 16 | 608 | 24 | 45 / 1 |

On the two primary families the mean realized reduction over the fixed 32 completions is 5.5 reserve-only, 14.375 fixed, and 38.75 for both decision-aware methods. The causal intervention is which observations are purchased before action: in email, 32 fixed observations over the 16 branches stayed at no admissible action, while 32 selected observations unlocked one in each. On the actual email graph, the selected eligible cut is `email.charset → email` with reduction 36; it preserves the frozen package-root scope. In importlib, selected evidence improves action choice across the completions, but does not make new branches actionable; the ordinary planner achieved the same actual effect 45 with one observation rather than two. In asyncio the best admissible action is unchanged in every completion; evidence policies bought zero observations and fixed purchases have zero value. This is evidence of bounded action selection, not new durable ability formation or new external objectives.

All actually applied shadow actions passed the independent safety gate, with zero root-scope losses. Three duplicate, three over-cap and three inadmissible-edge checks used the actual guard and were blocked with zero incremental debit. Optional observations cost one and only accepted actions cost one. Terminal scores and world identities were withheld from workers; only individually requested optional-edge labels were returned. Separate analysis recomputes world sets, receipts, cap, independent SQLite reachability and both all-world and realized effects from committed raw files; detached run agrees logically. The gate and raw record preserve refusals. Bits/utility are not actual runtime imports or changes to libraries. Correlated archive projections, artificially selected optional edge inventory and a specified utility do not support population inference or architecture superiority.

Resource accounting: 12 isolated worker invocations, 192 world-policy branches; each worker compiles its own table once and shares public-only decision memoization across branches. Total 15,744 compiled graph counterfactuals per run and 132 independent driver evaluations (plus independent analysis). On email the greedy and ordinary arms performed 9,216 and 12,672 measured planning value reads; on importlib 4,992 and 6,864. These are logical costs, not fungible currencies. Run wall 2.365 / 2.242s; shell-reported direct parent CPU .061 / .058s and reaped-child CPU .031 / .032s may miss bubblewrap descendants, so not asserted as complete CPU cost; preexisting hard limits remain. No instruction to edit source or real deployment was issued. No E3/E5 or measured reinvestment of saved publisher resources. Retire this package fixture after D01; pursue actual self-discovered candidate relation or action schema with a stronger rival in a different data family instead of adding repeated masks.

[Registration](PREREG.md) · [Audit](results/audit.json) · [Raw digests](results/run-status.txt) · [Reproduce](REPRODUCE.md)
