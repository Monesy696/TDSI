# PROOF-P01 | Physical native conformance, guarded by a target bound
2026-12-01 UTC; Dot cloud Linux x86_64, CPython 3.12.14, independent Debian CPython 3.13.5. Main unchanged at 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; public freeze 60118228cc8c072cc27ad792dc44d159cdb3910a. Limited E2. [Registration and proof](p01/REGISTRATION.md) · [Raw receipts](p01/results/primary.json.xz.b64) · [Independent recomputation](p01/results/audit.json).

Same learned 6-state s17 snapshot, same restarted native call protocol, no model fit or acquisition cache in this batch. Six access words and three suffixes (empty, A, Q) give 45 unique native queries with max length 5. Each query really performs two native reader calls. The full depth-5 policy and ordinary W both correctly predict the independently checked complete length-7 symbolic family with the new literal z. The guard does not use that independently evaluated truth for admission.

| Policy | Fresh development reader calls | Holdout correct | Wrong | Refused |
|---|---:|---:|---:|---:|
| Full finite depth-5 enumeration | 728 | 2,187 | 0 | 0 |
| Ordinary W, release- and scope-qualified bound | 90 | 2,187 | 0 | 0 |
| Blind W transplant to authored changed epoch | 90 | 2,186 | 1 | 0 |
| W with epoch binding, changed epoch | 0 | 0 | 0 | 2,187 |

The 638 fewer reads (87.6% of development reads) are physical, unlike the previous logical-membership savings. The resource is native observation count, **not** an all-in cost or new actionable capability. Terminal truth costs 4,374 reader calls shared per execution. Each primary, repeat and independently implemented audit made 908 development + 4,374 terminal calls; full experiment 15,846 calls, not 90. The previous acquisition of the graph is a sunk and shared cost, not ignored in its original ledger. Source review transferred 53,096 bytes; local build identity hashed 30,894,944 bytes per primary/replay. End-to-end shell timings (real/user/sys s) primary .08/.05/.03, replay .07/.05/.02, independent engine .04/.03/.00; no attempt to assign noisy per-arm time or price manual proof design at zero.

Synthetic negative changes the exact receipt for AAAAAAA after native execution. This lies outside the W suite by frozen rule; blind retest passes its entire suite and incorrectly predicts the terminal receipt. No claim of organic CPython drift. Guard correctly refuses the changed scope, not an assertion that the updated native behavior was learned. No generalization to multiline CSV, full parsed record content, other versions/dialects, or source-to-binary reproducible provenance. Both methods use known algorithms; an equivalently informed ordinary W pathway obtains the same benefit. Source direct compilation/modeling might reduce acquisition further and was not run.

Repeat from detached freeze produces byte-identical 85,731-byte raw JSON, SHA256 d0112318447082ad68219e3dac997c84c20f1eedef522146f5d92fc0871b517b; audit SHA256 bbe05bacb532bf2bf04aa769aa7ba45157a1a1b6be893b757242dd49130bb7a4. A pre-execution launcher bookkeeping typo (freeze value parsed as an object though it was a string) stopped before any native trial. Corrected launcher only; identical registered source and no prior trial/endpoint change.

Reproduce from checkout of the freeze using source pinned above:
```sh
curl -fLS https://raw.githubusercontent.com/python/cpython/v3.12.14/Modules/_csv.c -o source.c
cd experiments/EXP-004/runs-and-research/cycles/PHYSICAL-COST-PROOF-BOUNDED-CONFORMANCE/p01
# SOURCE_FILE is the absolute path to the downloaded source.
(ulimit -v 524288; LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 timeout 15s python trial.py "$SOURCE_FILE" > /tmp/proof.json)
/usr/bin/python3 audit.py /tmp/proof.json
```
Exact preregistered primary asserts the tested CPython binary digest; other builds cannot silently claim exact reproduction. Independent auditor can recheck the published raw data and recompute against its runtime.

Next: move from saved opportunities to purchased evidence. Use one common native-call ledger and unmodified saved contract plus a separately scoped streaming-decoder problem with true internal buffering. Compare regular W with equal right to reinvest, only-save, full recheck, and a standards-informed competitor; freeze old preservation and independent new tasks. Do not spend until a real legal contrast and independent scoring are specified. A nonzero numeric saving alone is not a gain in ability.
