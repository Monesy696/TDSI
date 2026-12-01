# BUILD-P01: learned leaf reuse, static obligations and downstream validity

**Development E2 | 2026-12-01 UTC.** Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93, source freeze 35b0b7b0499ca495d9dd68405edc32ed70463a4a, research PR #7. Debian 13 amd64, Python 3.13.5, pkgconf 1.8.1, GCC 14.2.0, native GMP 6.3.0, zlib 1.3.1 and Zstandard 1.5.7. Build materials are disclosed protocol fixtures around real native libraries, not vulnerabilities or defects in them. No added dependency or external validation.

| Arm | Initial zlib | Switched Zstandard | Down-rev transport |
|--|--|--|--|
| Scoped dependency DAG | 3/3 exact executions | 3/3 exact executions | Refuses before link |
| Ordinary pkgconf static | 3/3 exact | 3/3 exact | Refuses before link |
| Root-only cached closure | 3/3 exact | Actual link failure | **3/3 numerically exact but unauthorized** |
| First-seen DFS ordering | Actual link failure | Actual link failure | Refuses before link |
| Public-only flags on static link | Actual link failure | Actual link failure | Actual link failure |

The same three leaf dependencies were acquired from real pkgconf receipts, persisted and validated in an actual linked C executable before and after the trial (same integer, CRC and Zstandard version). Native libraries did not change. Fixture archives form a diamond: stack depends on coeff and transport, both need GMP; transport additionally needs its current codec. After phase change, root and coeff metadata **and archive** identities stay byte-identical, while the transport archive and private obligations change. Ordered quotienting is not enough by name alone. First-seen DFS places GMP before transport and actually fails on GMP symbols in both valid worlds. The old closure fails on the switched ZSTD symbols. In the version-negative branch, transport reports version 1 against an unchanged >=2 requirement; stale flags run and produce all three expected values but still violate admission. Ordinary pkgconf recognizes the same version constraint. These controls distinguish a correct output from a legally qualified reusable capability.

**Held independent test.** An actual C stack executes GMP (integer and next-prime), compresses and decompresses through the corresponding real static archive, verifies roundtrip bytes, and prints data. The independent scorer recomputes the GMP result, FNV-1a and next prime with Python arithmetic for exponents 17, 31 and 67, not through pkgconf or the C modules. Zlib and Zstandard implement the same external task, so a link and executable success measures substitutable scoped composition rather than a numeric score advantage. A subject with appropriate order and scope checks can execute six held inputs; an ordinary strong method ties. Private dependency declarations are explicit, local direct flags are derived from the fixture role, and inference is restricted to the designed acyclic grammar. This is not autonomous discovery or a general resolver claim.

**Costs and reproducibility.** Common leaf acquisition: six pkgconf calls with 47 combined response bytes and a 592-byte retained leaf file. Per phase unique metadata-file bytes 335 / 338 / 335 (logical bytes, not total I/O), and nine row-scoped native commands returned 71 / 74 / 50 stdout+stderr bytes. Ordinary complete static native command returns 39 / 51 / 136 combined stdout+stderr bytes, last an error. A public-only native call was also measured per phase. Persisted phase plans are 582 / 596 / 537 bytes including identity, plus 141 B for the old root-only record. Do not conflate metadata sizes or command output with equal total learning costs. No shared hard data budget was enforced in this development round.

Raw 11,968 bytes, SHA-256 fa10e126410fccac75a0c8de5d8183ca82e820840809fe660596dbb5afc30922; independent audit 7b8c4884f14cfa2bc97ea9b13ac1f470c3384d745696531d615b09c0cc3981c7. Primary and clean detached run matched byte-for-byte, including symbol/link failures and independent audit. Primary wall 1.02 s, audit 0.02 s; detached 0.75 s, audit 0.02 s. Outputs normalize ephemeral current-scope paths; byte counts refer to received original stdout and stderr. This is independent code scoring, not outside review or E5.

From the source freeze:
```sh
P=experiments/EXP-004/runs-and-research/cycles/NATIVE-BUILD-DEPENDENCY-COMPOSITION
export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
ulimit -v 524288
timeout 90s /usr/bin/python3 "$P/trial.py" > /tmp/build.raw.json
timeout 90s /usr/bin/python3 "$P/audit.py" /tmp/build.raw.json > /tmp/build.audit.json
sha256sum /tmp/build.raw.json /tmp/build.audit.json
```
Compare to the result commit's artifacts. Next: test whether actual provision of a scoped transitive archive attestation, not arbitrary command-byte truncation, lets a retained approved subgraph purchase an independent downstream build under a common fixed receipt cap. Reject a follow-up if authoritative ordinary access can bypass the proposed budget, or if no distinct lawful assignment exists.
