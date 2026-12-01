# DOMAIN-P02: prove a late witness irrelevant before spending its budget

**Development E2 | 2026-12-01 UTC.** PR #7 research branch only, main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93. Source freeze 9d9e1cbce3d96455d409f65833b0ac3a7bcfc6f6. Debian 13 amd64, system Python 3.13.5, SymPy 1.13.3. No paid resources, external validation, or E5.

| Arm | Exact base scope passes | Exact new calibrated scope passes | Semantic wrong / 100 | Unauthorized / 100 | Refusals / 100 | Current bytes across five separate paths |
|--|--:|--:|--:|--:|--:|--:|
| Reachability-guided reinvestment | 3 | 2 | 0 | 0 | 50 | 256 |
| Ordinary exact real-preimage | 3 | 2 | 0 | 0 | 50 | 256 |
| Always acquire source | 3 | 1 | 0 | 0 | 60 | 256 |
| No reinvestment | 3 | 0 | 0 | 0 | 70 | 192 |
| Incorrect open-edge model | 2 | 2 | 4 | 20 | 20 | 288 |

Each path carries two genuinely saved DOMAIN-P01 artifact contracts (common graft, 256 historical receipt bytes across two independent historical paths), with their prior raw SHA checked. Current per-path limit is 64 B, hence 320 B including graft; table totals sum budget use in five nonpooled paths. Both old capabilities preserve all nine fixed probes per artifact, before and after, on all five paths. Counts of wrong and unauthorized can overlap. UNDEFINED is a semantic result, not a refusal.

**Why buying differently works.** Prior artifacts share a reduced value but can disagree on the exact input set {-1/2,1,9/2}. A witnessed current square-plus-offset map covers [L,+infinity). If L is strictly greater than 9/2, no disagreement is reachable. Where source is available, guided policy spends its final 32 B on the independent affine calibration instead of an irrelevant source refresh and completes both base and calibrated contracts. Always-buy spends the 32 B on source and is denied calibration. If source is absent and irrelevant, the conservative baseline can still realize the new calibration because the empty receipt costs zero bytes, though it invokes another child. That world is not an advantage in solved tasks. At L=9/2, x=0 reaches the disagreement and the safe method spends the final 32 B on the source instead; no available source means refusal. Stale range epoch invalidates both new contracts regardless of algebraic prediction.

**Controls and decoupling.** The incorrect open-edge control publishes at the closed edge: two numerically wrong answers (base and calibration at x=0) in each of two edge worlds, and 20 unauthorized answers when the indispensable source is missing. Mature ordinary SymPy real-preimage queries exactly match safe policy spending, outputs, admissions and response counts; no independent relative advantage. No-reinvest shows that inference alone does not grant the calibrated task. Algebraic grammar, candidate set, contract sequencing, receipt widths, and explicit epochs are provided; the next callable is not autonomously invented. Claims apply to this bounded mechanism, not arbitrary interval proofs or active-search optimality.

**Accounting and integrity.** Safe selective or ordinary has one source purchase, two calibration purchases, 9 native calls, 1 absent receipt, 1 budget denial and 495 B state writes (then reread). Always-buy has two source purchases, one calibration purchase, 10 calls, two absent receipts/two denials, 490 B state writes. No-reinvest has one source purchase, no calibration, 7 calls, one absence, no denials, 491 B state writes. Raw includes versioned requested/received bytes, solved and reachable sets, fsynced state bytes/hashes and old/new queries. The retained prior artifact file read is 21,104 B, not part of current response cap and not assumed free. Time and memory limits apply as preregistered, not a claim the two methods had identical CPU costs.

Primary 25,505 raw bytes (SHA-256 a2308aff56d60dff2e02fc7ac311a0121c68718951833525fcc0ce1916cd4fad); auditable ledger and semantics SHA-256 5e8098a716e3988797265ba75eacacd4170c5f43aafa2177564d44685110d36f. Corrected transport check only: Git read returned HTTP 503 immediately after publication, so both PR and branch SHA and identical frozen tree were explicitly rechecked before running; no duplicate publication. Detached replay raw and audits matched byte-for-byte. Primary/analyzer 13.94/0.03 s; detached/analyzer 13.90/0.03 s. The independent audit evaluated original exact fraction expressions and jointly recounted receipts, provenance budgets and persisted checksums; not external reviewer confirmation.

From the verified source freeze, run with C locale, deterministic hash seed and the existing system Python/SymPy:
```sh
P=experiments/EXP-004/runs-and-research/cycles/NATIVE-PARTIAL-DOMAIN-COMPOSITION/reach
export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
ulimit -v 524288
timeout 90s /usr/bin/python3 "$P/trial.py" > /tmp/reach.raw.json
timeout 90s /usr/bin/python3 "$P/audit.py" /tmp/reach.raw.json > /tmp/reach.audit.json
sha256sum /tmp/reach.raw.json /tmp/reach.audit.json
```
Published payloads exist at the subsequent result commit. Stop this symbolic line: the strongest ordinary comparison accounts for its gain. Next, look for a structurally larger native multi-dependency task and run a bounded first contrast only if there is genuine executable, separately testable growth.
