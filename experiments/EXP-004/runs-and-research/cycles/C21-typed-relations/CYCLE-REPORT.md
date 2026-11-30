# C21 | Learn a new role-sensitive relation in an 80-node directed graph

2026-11-30 UTC; [registered](PREREG.md) and frozen at `486d5fe3fad3eb75d376e64e383c40186d247ef3` (tree `b9d61622fc0060985244156a1badff7324073f62`). Prior result `0ca619d55a9cb3a526791e3f67d2a5ad7f26a41a`; main `a47831495bfb14774e5e14147227c56136b41bea`. Actual Dot cloud, Debian 13 x86_64, Python 3.12.14 parent, 3.13.5 boxed child, bubblewrap 0.12.0.

## What grew

Each build learns an executable typed adjacency layer from 64 legal fact rows. Two subsequent isolated fits receive four legal positive/negative examples each and consider the same 64 oriented join templates. Neither the answer path nor the held-out upper targets is provided. Before knowing which operator to call, the learners find two compatible explanations: a chain `r0(x,h), r1(h,y)` and a convergence `r2(x,h), r3(y,h)`. The next four examples distinguish them in the two stable worlds. A *new executable view* with the chosen orientation and shared bridge variable is persisted separately from label history. A fresh terminal loads that state and actually uses the typed relationships to produce Boolean membership and, where positive, a real bridge witness.

| Case | Surviving template count v1→v2 | Indexed exact v0→v1→v2 /32 | Ordinary join exact v2 | Raw inlined exact v2 | No base exact v2 |
| --- | --- | --- | ---: | ---: | ---: |
| Chain | 2→1 | 0→0→32 | 32 | 32 | 0 |
| Convergent | 2→1 | 0→0→32 | 32 | 32 | 0 |
| Alias | 2→2 | 0→0→0 | 0 | 0 | 0 |
| Context mix | 2→0 | 0→0→0 | 0 | 0 | 0 |

Stable per-world v2 shows 12 true memberships with a checked witness, 20 legitimate negatives (eight cross-components), and zero wrong; across all four v2 worlds indexed, ordinary and inline each yield 64 exact and 64 refusals on 128 valid requests. Cross-component and unseen source components were never in training pairs, but the base facts were available legally. Their coverage measures executing a learned relation on unlabelled pairs, **not** generalizing to another graph generator or to unseen raw graph facts. One out-of-type request was correctly refused at each of 48 terminal checkpoints independently of the denominator. Ablation removes access to derived and raw base facts; labels alone did not recover an executable view. The raw inlined arm succeeds with exactly the same facts, and an ordinary bidirectional relational join gives identical decisions; this is evidence of dependence on base knowledge and the disambiguating examples, not an organizing mechanism with unique effectiveness. No evidence that the grammar, type system, or research goal itself was discovered.

## Cost and self-audit

Cumulative ledger exactly 64 edge and 8 label disclosures per graph informed trajectory or 8 labels for the no-base diagnostic. Index creation visits the 64 incoming facts. In each stable trajectory all informed policies test 128 templates over both fits and execute 301 fit-plus-terminal pair evaluations. Indexed uses 410 keyed reads; ordinary uses 602 keyed reads plus 163/164 local entry visits; raw scan performs 26,240 raw edge visits without indexes. For a stable indexed trajectory, cumulative serialized reads/writes are 6,674/8,110 B vs raw scan 3,429/4,216 B; access and traversal units are not interchangeable and per-arm timing is not measured. Complete metrics for all arms and both nonconfirming cases in [independent reconstruction](results/audit.json). Two successful runs, 96 isolated processes each; original 2.246s wall/0.380s CPU, replay 2.351s/0.363s CPU; parent RSS 13,696 KiB and max child 9,772 KiB both, not the simultaneous process-tree total. Raw input/output, scalar costs and fit alternatives retained. Aggregate IPC 31,508 B in and 61,171 B out per run; recorded snapshots separate. No paid compute.

The oracle independently joins all legal facts, checks the registered source roles and all held-out outputs, reconstructs fit elimination including early stops and verifies digests/counters. No feedback path from terminal to fit; deterministic logical replay separately run. This is internal E2, not external independent personnel review. The four forms are chosen mechanisms, not four random semantic families. Distinct aliases and context mismatch exhaust this grammar rather than proving a universally absent relation. No resource or accuracy inference from a weaker raw scan alone. Historical RA measurement and E3/E5 remain open. No tuning or correction needed.

## Next decision

Build on the exact archived C21 rule artifacts, rather than re-deducing them from the known intended paths. Introduce a single newly observable edge role crossing components and test whether a verified prior join can become one input to a newly formed relation. Compare with a strong ordinary fused join on the same data and an explicitly equivalent inline expansion. The alias case suggests a separate future test of paid questions picked to distinguish live interpretations; no credit for merely spending a new sample.
