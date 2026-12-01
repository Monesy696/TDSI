# BUILD-P02: ordinary direct access is sufficient and cheaper

**Development E2, 2026-12-01 UTC.** Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93, frozen source 8f9cdcf2b6e48957900e4791b399067000c35978, research PR #7 only. Debian 13 amd64, Python 3.13.5, GCC/C++ 14.2.0, pkgconf 1.8.1 and existing GMP++/zlib/Zstandard. No new dependencies, spending, external review, or E5.

| Path (80 B exposed receipt ceiling) | C stack with zlib | C stack with Zstandard | Invalid transitive version |
|--|--:|--:|--:|
| Ordinary direct native query | 3/3, 57 B | 3/3, 75 B | refuses, 1 B |
| Scoped archive reuse + extension | 3/3, 78 B | 3/3, 78 B | refuses, 33 B |
| Full old review then native query | 0/3, 40 B | 0/3, 52 B | refuses, 1 B |

Each old eligible executable remains 3/3 before and after as an independent native run. The new held executable at n=19,29,59 consumes the preserved C stack (GMP, codec roundtrip, exact arithmetic result) and actually generates a second report line, n!, through GMP C++ stream output. Independent Python big-integer, FNV, primality and factorial recount verifies both lines, not just exit status. All paths correctly refuse the invalid transitive version. Two distinct exact build scopes are demonstrated; none of the six answers establishes a superiority in task count.

Scoped policy rehydrates two suitable approved BUILD-P01 closures from actual pinned results and validates complete archive/metadata identity with the 33 B status+digest receipt; 11/18/16 B pay for the new public/private/native leaf facts. It performs the downstream task when full old recheck cannot afford the next receipt (offered 57/75 B after spending 40/52 B). However, **that is not a mechanism advantage over the strongest ordinary method**. Ordinary direct is cheaper by 21 B and 3 B respectively, and succeeds without relying on archival scope. No artificial restriction of complete native access and no post-hoc tightening of cap. Close this line under the registered gate; do not treat the full-review comparator as the strongest baseline.

Costs count one status octet plus actual stdout exposed through the defined local broker. Full-review denials still ran the provider commands to measure actual payload; withheld stdout and stderr are recorded for audit but consumed only in the provider. Wrong-version native refusal sends an empty-content status; its unforwarded diagnostic was 136 B. Ordinary direct uses one native query per scope, scoped reuse one digest and up to three native queries, full review up to two native queries. Inherited ledger file is 11,968 B; underlying compiler, archive hashing and child launches are not made free by the 80 B interface ceiling. Local laboratory consented scope, not external signing or a security boundary.

Primary 8,786 raw bytes SHA-256 7b7e44f8316e27240114d4c5bad7d6815d01f77f4b9049f55d382dc6e92cdff9, independent audit SHA-256 9057dbaa76ab9aa06cbbd7a0464e46d65ab9e09786734c506bdcf03801b6a9f8. Detached source-frozen replay and audit byte-identical. Wall seconds primary/audit 1.97/0.01; detached/audit 1.82/0.02. Audit independently reconstructs admitted frames, remaining space, successful/preserved semantics and version blocks. It is not external confirmation.

From source freeze:
```sh
P=experiments/EXP-004/runs-and-research/cycles/NATIVE-BUILD-DEPENDENCY-COMPOSITION/attest
export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
ulimit -v 524288
timeout 90s /usr/bin/python3 "$P/trial.py" > /tmp/build2.raw.json
timeout 90s /usr/bin/python3 "$P/audit.py" /tmp/build2.raw.json > /tmp/build2.audit.json
sha256sum /tmp/build2.raw.json /tmp/build2.audit.json
```
Published evidence is in the result commit. Before selecting the next scope, review the original CL-DEV-001 and delayed evidence goals and audit what the collected evidence can distinguish about capacity formation, reinvestment, and independent improvement, without pooling incompatible trials.
