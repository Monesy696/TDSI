# EQ-P01 | Existing scalar abilities generated evidence for a native joined-key relation
2026-12-01 UTC; managed Linux x86_64, CPython 3.12.14 SQLite 3.53.1; independently authored SQL and reconstruction on CPython 3.13.5 SQLite 3.46.1. Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93. Frozen experimental SHA d31a344de3a94485f3cdb45afbf08df24f96c907. [Registration](p01/REGISTRATION.md) · [Raw](p01/results/primary.json.xz.b64) · [Audit](p01/results/audit.json).

The system reopened actual scalar tables and independently generated 390 admissible collision probes (from 35 deduplicated transforms after a supplied width-cut synthesis grammar); no SQL output used in generation. On two in-family SQLite epochs it induced the join-compatible key relation, and in a third real epoch it refused where the grammar was contradicted. On changed NOCASE the selected legal probes were the common scope sentinel then B/b, Å/Å, ﬅ/ﬆ, s/ſ. The surviving relation is casefolding **or** uppercasing for one-byte letters with identity elsewhere; different output keys imply the same measured equality. No claim that learning uncovered the exact internal implementation or a complete transferable collation. No hand-supplied winning transform/operator assignment; grammar widths, roles and identity were supplied. The learned relation is defined by its trace and domain.

| Arm | Baseline BINARY correct/wrong/refused | Changed NOCASE | Outside grammar RTRIM | New SQLite calls by scope |
|---|---:|---:|---:|---:|
| Induced active | 24/0/0 | 24/0/0 | 0/0/24 | 7 / 5 / 1 |
| Ordinary exact minimax, same grammar | 24/0/0 | 24/0/0 | 0/0/24 | 7 / 5 / 1 |
| Unpartitioned/global operators | 24/0/0 | 14/10/0 | 0/0/24 | 3 / 4 / 1 |
| Fixed lexical probes | 5/0/19 | 5/0/19 | 0/0/24 | 8 / 8 / 1 |
| Guarded old only | 24/0/0 | 0/0/24 | 0/0/24 | 7 / 0 / 0 |
| Blind old only | 24/0/0 | 16/8/0 | 22/2/0 | 7 / 0 / 0 |
| Standards given to program | 24/0/0 | 24/0/0 | 24/0/0 | 0 / 0 / 0 |

All guards on unsupported text/length/types refuse; old snapshots reopen unchanged. The same five receipts and all independent framed queries match an ordinary exact planner because binary split product and worst survivor count induce the same order for this fixed live set. Standard-informed SQLite semantic rule solves more with zero fresh training calls, not proof of learned power or advice to replace ordinary SQL.

Primary/replay each run 65 paid internal SQL acquisitions across all arms, then three untouched terminal joins with separately populated TEXT columns (144 inserted test rows total); independent audit uses 137 queries with a different implementation (72 terminal checks + 65 receipt checks). Reported active candidate pairing/search work 42,039 + 40,889 + 13,650 projection-score units, and 168,984 + 112,548 + 112,320 = 393,852 application-wire bytes including full table inputs and old reopen. This score-unit definition does not include construction/materializing 144 recipes per fit, sandbox setup, or native source review; actual process wall/user/sys seconds 1.29/.15/.09 for primary, 1.28/.17/.06 for replay, .26/.24/.01 for audit. Prior acquisition of 3,375 scalar calls is provenance, not zero-cost training; no all-in speed claim.

Raw 10,162 B SHA256 b057501a0bcc395142ec21dce250eee7cea174987d2f6c024079ef7797a7c67f, byte-identical detached replay; independent audit SHA256 2ab9720fd62e2813e59523d0dd6d51a224ffd1a31e67471d99c3edf76dfe9708. The original auditor path selected the parent just above p01 rather than runs-and-research and could not find prior raw data. [Failed auditor log](p01/results/audit-path-failure.log) is preserved (private temporary path redacted). Corrected path alone; original frozen experiment and raw bytes unchanged. Reproduce trials from frozen source using LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 timeout 20s python p01/trial.py > /tmp/equality.json; invoke the final-published p01/audit.py with independent Python 3.13.5.

Next: use the newly admitted equality relation as an input to a longer persistent contract, e.g. a legal native foreign-key role change where child and parent use competing collations, and only generated off-diagonal injections identify which operator applies. Do not repeat probes just to scale n or search for an advantage.
