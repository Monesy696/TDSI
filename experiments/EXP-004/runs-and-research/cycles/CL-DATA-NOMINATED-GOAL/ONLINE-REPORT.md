# UCD-ONLINE-P1: a nominated boundary operator works at an append-only sink

**2026-12-01 UTC, held development.** PR #7 only; main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; frozen fc1b2136519359fdf1a9a4fe3f502b4d34438c02. Debian 13 amd64, CPython 3.13.5 Unicode 15.1 and native ICU 76 Unicode 16 on the declared input alphabet. No personal strings, paid resources or E5.

| Arm | Exact / 28 | Refusals | Wrong completions | Invalid committed prefix cases | Emitted before EOF |
|--|--:|--:|--:|--:|--:|
| Saved certified boundaries | 25 | 3 | 0 | 0 | 215 B |
| Ordinary native ICU incremental | 25 | 3 | 0 | 0 | 215 B |
| Full retained normalized buffer | 25 | 3 | 0 | 0 | 0 B |
| Normalize each chunk then append | 0 | 2 | 26 | 26 | 880 B |

The 24 held official groups (12 Hangul, 12 other) were disjoint from the old hash-development groups. Late reorder adds one positive. An actual versioned table holds 895 native ICU boundary observations (736 safe begins, 1,912 B serialized). Fresh workers load and use it to compute safe online prefix emissions. Parent writes each to disk and fsyncs the one-way journal before sending the next chunk. The independent auditor checks every committed prefix against the final whole official/reference output, including aborted streams. This executes the scoped boundary operator nominated by earlier failures; the algorithm, scope and authoritative ICU predicate are supplied, and the preparation calls are not free.

Across the 24 official cases the boundary arms retain no more than 9 B, whole buffer 18 B, with shared raw/zlib representation. Both boundary arms emit before EOF in every completed positive, 210 B across all 25; another 5 proven prefix bytes came from the long stream before cap refusal. Safe arms refuse stale authority and out-of-palette input too. Long same-class marks followed by a lower-class mark make early commitment unsafe. Safe boundary methods retain at most 46 B and refuse attempted 53 B suffix against the frozen 48 B cap; whole-buffer attempts 51 B then refuses. Eager no-boundary output finishes incorrectly. This is a binding limit on the specified serialized handoff state, not an RSS comparison or an information-theoretic proof about all possible encodings.

Mature ordinary ICU normalizeSecondAndAppend and live boundary properties match the saved-table approach in results and bytes. True gain versus full buffering is safe early release and smaller handoff, not independent superiority. Next test a genuinely different output (online exact normalized-position match events that consume the existing committed stream), with independently fixed semantics and ordinary ICU + exact matching. Close if it only renames normalization or conflates raw and normalized coordinates.

Primary 76,689 B SHA-256 163cfe8c022a5c8bd3df5d1fd122263917c2606d39c32aec6e315611db94bfeb, audit SHA-256 89ca1c483100f1fd5c446950009b4ae0c25fd15ea67185856b48edb6886a4c96. Detached replay exact, primary/analyzer 4.13/0.19 s, detached/analyzer 4.13/0.21 s. From source freeze:
```sh
P=experiments/EXP-004/runs-and-research/cycles/CL-DATA-NOMINATED-GOAL/online
export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
ulimit -v 524288
timeout 90s /usr/bin/python3 "$P/trial.py" > /tmp/ucd-online.raw.json
timeout 90s /usr/bin/python3 "$P/audit.py" /tmp/ucd-online.raw.json > /tmp/ucd-online.audit.json
sha256sum /tmp/ucd-online.raw.json /tmp/ucd-online.audit.json
```
