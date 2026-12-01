# STREAM-P02 | A single bounded correction unlocked observed budget-to-skill conversion
2026-12-01 UTC, Linux x86_64, CPython 3.12.14 with independent code/scoring on 3.13.5. Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; freeze f748dee3b93911732e3dd3d6c97c32ba4f4e024b. Limited E2, no E5. [Unchanged P01 failure](P01-REPORT.md) · [P02 freeze](p02/REGISTRATION.md) · [Raw](p02/results/primary.json.xz.b64) · [Audit](p02/results/audit.json).

Every arm starts from the same learned CSV snapshot and freshly verifies it. Each preserves the old 2,187/2,187 held-out results (zero wrong/refused). The eligible decoder arms train only on native paired receipts and finite word-only conformance responses, then reopen their graph for scoring in isolation. The terminal inputs are fresh literals and distinct stream splits; the auditor uses a separate split and runtime.

| Arm | Native old + new | Cash left | New correct / wrong / refused | New learned contract |
|---|---:|---:|---:|---:|
| Full old verification then buy | 728 + 0 | 0 | 0 / 0 / 729 | 0 |
| W only-save | 90 + 0 | 638 | 0 / 0 / 729 | 0 |
| W, suffix, horizon 5 | 90 + 200 | 438 | 0 / 0 / 729 | 0 |
| W, ordinary prefix, horizon 5 | 90 + 198 | 440 | 0 / 0 / 729 | 0 |
| W, suffix, horizon 13 | 90 + 254 | 384 | 729 / 0 / 0 | 1 |
| W, ordinary prefix, horizon 13 | 90 + 272 | 366 | 729 / 0 / 0 | 1 |
| W plus authored standard | 90 + 0 | 638 | 729 / 0 / 0 | 0 learned; 1 supplied |

The old five-symbol limit is confirmed as a binding *separate* engineering constraint: suffix refuses DQQAQQ and prefix refuses DQQQAQ before either can make a native read, with 438/440 remaining. With the preregistered bound, suffix actually requests length 6 and prefix length 7. Both learn five states with no authorized hidden state data. Of 729 symbolic outputs, 3/5 overlap a paid development shape for suffix/prefix despite the novel literals/chunks; on completely unqueried shapes they are 726/726 and 724/724 respectively. Both out-of-scope guards refuse. All original negative results remain.

**Causal and comparative boundary:** under this fixed call budget the full-old method cannot buy any new receipts, and only-save preserves the budget without learning. Processing actually paid for new native evidence and produced one additional scoped executable capability in both ordinary learning approaches. Suffix spends 18 fewer native decoder calls here, with reported application IPC 11,569 vs 12,310 B, but it is a mature method and does not give a unique TDSI advantage. The directly authored standard solves with zero new native calls; no general UTF-8 or whole-lifecycle speed/price conclusion. The new unit predicts strict streaming unfinished/malformed/clean status on a narrow typed alphabet; it does not decode arbitrary text.

Each of primary and detached repeat executed 2,192 total development calls across all arms, plus 7,290 fixed terminal calls; audit 2,192 development plus 8,019 separately counted terminal calls. Native certificates reuse the earlier 53,096 source bytes and reread the pinned 30,894,944-byte executable in the primary/repeat. Whole-process (real/user/sys s): .52/.15/.12, .42/.11/.06, .06/.06/.00. Raw 440,496 bytes, SHA256 280ecdc8b9d0dd0b34cf9c154f3ac5f0cb09d5338e45c8f74504bfbd54b18903, detached replay byte-identical; audit SHA256 07b25aa801b845fd0a0b83ac8c16ac592a1db15744c6ec62617246152527b8cd.

Reproduce from checkout at freeze, from this directory:
```sh
(ulimit -v 524288; LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 timeout 30s python p02/trial.py > /tmp/stream2.json)
/usr/bin/python3 p02/audit.py /tmp/stream2.json
```
Exact replay requires registered interpreter digest. For generic independent checking, decode the raw data and pass it to audit.py.

**Stop:** one corrective repeat was preregistered and completed. Do not widen UTF-8 membership through further micro-assays to chase a winning comparison. Next distinct question: whether independently acquired byte-stream and CSV abilities compose under a real adapter policy change, e.g. native BOM-preserving vs BOM-stripping streaming codec. They currently expose validity/pending rather than emission identity; a blind composition that assumes validity implies identical output should fail on at least one legitimate input. Require new legal bridge evidence, scope refusal, frozen external outcome, and informed conventional composition on the same evidence.
