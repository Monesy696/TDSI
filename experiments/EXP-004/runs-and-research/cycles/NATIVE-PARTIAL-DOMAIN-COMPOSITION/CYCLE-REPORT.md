# DOMAIN-P01: reuse pays for two late witnesses, with ordinary parity

**Development E2, 2026-12-01 UTC.** Research branch/PR #7; main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93. Source freeze a0334caad169264746f0d054758d331839a9f811, Debian 13 amd64, system Python 3.13.5, SymPy 1.13.3. No external service, paid resources, external review, or E5.

| Arm | New valid scopes / 2 | Old scopes retained / 4 | Wrong outputs / 48 | Refusals / 48 | New receipt bytes | All receipt bytes (sum of 4 separate paths) |
|--|--:|--:|--:|--:|--:|--:|
| Reuse + reinvest | 2 | 4 | 0 | 24 | 224 | 480 |
| Ordinary exact + versioned reuse | 2 | 4 | 0 | 24 | 224 | 480 |
| Reuse without reinvestment | 0 | 4 | 0 | 48 | 0 | 256 |
| Full recheck + acquire | 0 | 4 | 0 | 48 | 128 | 640 |
| Erase original domain | 0 | 4 | 5 | 24 | 224 | 480 |

**What changed.** On each complete world, the old receipts cost a common 64 B. Full review spent another 64 B, leaving 32 B for the first late observation and no budget for the second (exact 160 B path). Reuse saved the 64 B reread, bought both 32 B observations and spent 128 B. Reuse-only saved that reread but bought no new evidence and acquired no new tested scope. The ordinary exact baseline used the same certified scope and cache permission, bought the same evidence, and gave exactly the same evaluated answers and outputs. This supports a scoped reinvestment effect relative to the two interventions, not independent algorithmic advantage or a generally optimal exploration policy.

**New executable artifact.** Both complete paths learned the same reduced value (7x-9)/(7-x); the persisted operands yielded different excluded domain points: A {1,2,7,9/2}, B {-1/2,2,7}. The excluded value 2 of B's outer function has no finite bridge preimage; x=2 remains forbidden independently as the bridge pole. Terminal evaluation directly evaluates unreduced factors with exact fractions, not the displayed expression; all 24 valid-scope terminal queries passed in the two safe reinvesting arms, including all actual finite new holes. Discarding the original domain produced 3+2 wrong ordinary numeric answers. The settled old contract is 10 fixed outputs per world, assessed both before and after learning (not a blanket proof for all old inputs).

**Negative controls and cost.** The missing bridge yielded zero bytes and the late stale bridge charged an actual 32 B but failed the version gate; both refused all 12 queries each. The early probe also exposed no bridge bytes. Full recheck caused four budget denials before invoking the native bridge. Each active complete/negative group had 20 native calls and five no-byte results; full review 24 calls/four no-byte results and reuse-only 12 calls/four. Invalid purchases are retained in raw. State writes for reinvest and ordinary were 1,309 B per group (plus rereads and fsync per record), versus 912 B only-reuse, 1,216 B full recheck, 1,278 B unsafe. Primary and replay each reconstruct the same 42 state-file checksums with the supplemental verifier. Receipt cap is not a matching full CPU or storage-cost claim; templates, receipt availability and allowed grammar are designed, not autonomously discovered, and persisted state reload is in-process.

**Independent recount.** Raw 21,104 bytes, SHA-256 07f67934288b4e8c7b3d4a7adfd35f5d6cd70ac27793434823d1b437ba4ed230; audit SHA-256 dba652bfb988f02e046ce06e278a474030abd5af95c27c5fb5b11142745c770a. Detached primary and audit outputs matched byte-for-byte. Wall seconds: 27.66 trial / 0.03 audit; detached 27.17 / 0.02, with one 90 s timeout and 512 MiB address-space cap per invocation and a 5 s timeout on authority calls. Two pre-trial shell wrapper failures in [launch notes](results/LAUNCH-NOTES.md), with no experimental invocation. Operator does not receive final evaluator feedback. Independent evaluator code, not an external person.

From the source freeze, run:
```sh
P=experiments/EXP-004/runs-and-research/cycles/NATIVE-PARTIAL-DOMAIN-COMPOSITION
export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
ulimit -v 524288
timeout 90s /usr/bin/python3 "$P/trial.py" > /tmp/domain.raw.json
timeout 90s /usr/bin/python3 "$P/audit.py" /tmp/domain.raw.json > /tmp/domain.audit.json
sha256sum /tmp/domain.raw.json /tmp/domain.audit.json
```
Compare to the results directory from the subsequent PR result commit, not to files in the source freeze. Next proposed falsifier: if a persisted capability's concrete domain uncertainty can be shown irrelevant only after transport through an independently witnessed restricted range, can the system buy a different late observation and execute a distinct downstream task without wrong admissions on a near-boundary negative? Share the strongest equivalent normal range/domain reduction, cap, and metadata. Do not rerun this grid by adding identical worlds.
