# ZIP-P01: a learned range map buys new payload, but ordinary indexing ties
Executed 2026-11-30 UTC in Dot Linux cloud; code freeze 2589236170bf81340dd42e72493c5ff385e1fe85, main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93. [Pinned public archive](https://codeload.github.com/json-schema-org/JSON-Schema-Test-Suite/zip/e2a68a15cd490750fd6b95e604e4054d7d978d1f), SHA-256 b5db4bb8d37b4c9ecdfed251af891620b2ae094d4c1638467cb47593c5bc68f6, 159,256 B. [Preregistration](P01-REGISTRATION.md), [format specification](https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT). Actual archive byte offsets and bytes; laboratory delivery cap, not HTTP billing, authority bypass, remote service limits or a performance comparison. No member executed.

Two early receipts (19,458 raw bytes total) construct a 127-entry version-bound index with real compression and address metadata. Stage 1 additionally used it in new process to retrieve and verify ref.json. This total 21,586 raw B is identical in all arms. Only the directory map, not payload, travels to stage 2. Scoped learner and optimized conventional indexing (standard ZipFile on sparse materialization of the same metadata) both selected the same four legal byte reads and actually reconstructed previously unread ref-legacy.json and vocabulary.json. All 127 entries in each map and the old/new bytes were independently checked using native ZipFile on the complete immutable archive, not a score sent back to the learner. One absent task always refuses.

| Arm | Exact new / 2 | Wrong | Refused | Cumulative raw B | Lab wire B |
|---|---:|---:|---:|---:|---:|
| Retain/reinvest typed | 2 | 0 | 0 | 23,999 | 32,521 |
| Strong ordinary retained | 2 | 0 | 0 | 23,999 | 32,521 |
| Retain, no reinvest | 0 | 0 | 2 | 21,586 | 29,046 |
| Cold map lost | 0 | 0 | 2 | 21,714 | 29,358 |
| Stale index identity | 0 | 0 | 2 | 21,586 | 29,046 |

The cold process rereads the 128-byte suffix before its directory request is actually denied by the common 25,000 raw B cap. The fixed strategy of fully repeating map reads then taking the exact same new reads would require 43,457 raw B (21,586 + 19,458 + 2,413); this is a deterministic counterfactual for that specified strategy, not a universal lower bound for all cold ZIP readers or an uncapped run. Retained paths spend 2,413 actual new raw B and prove two new *member reads* under the existing callable, not two autonomous general abilities. Serializable map/identity is 16,767 B; cold snapshot 92 B. No claim of reducing combined state/query bytes for arbitrary workloads or CPU parity.

Unchanged raw replay 241,412 B SHA-256 2e42bc6abdc52b516ccc50099ca35e50e58d9e63baf068d1b524f6ce936fd3b7. Outer wall 0.622/0.591s; audit 0.032s. Reproduce with pinned source and `timeout 90s python trial.py ARCHIVE >primary.json; timeout 90s python audit.py primary.json ARCHIVE`, LC_ALL=C, PYTHONHASHSEED=0 and 512MiB wrapper AS. [Raw](p01/results/primary.json.xz.b64), [independent recomputation](p01/results/audit.json), [hashes](p01/results/sha256.txt). Close this index-only gate, not evidence for autonomous new representations.

### Ordering qualification
The first-stage member underwent CRC/size and scope checks inside its running worker before the second stage. The separate native ZipFile comparison ran afterward in audit.py; it was not a pre-use independent matching gate. Thus the result establishes internally checked reuse followed by independent verification, not the causal effect of adding a separate verifier that can block stage 2. No raw output, test, budget, or conclusion about matched indexing changed. Any future verifier-gating intervention must deny the second stage before the worker can act.
