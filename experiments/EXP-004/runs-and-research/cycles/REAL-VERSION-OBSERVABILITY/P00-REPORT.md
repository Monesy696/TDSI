# TZ-P00: real offset and inverse-mapping oracle verified
Preregistered and frozen at `1eb39224b52b5d5fa0d4dea4a99960aa02567d04`. Downloaded the three IANA data tarballs directly, hash-checked and compiled in separate local directories using glibc zic 2.41, no change to system timezone. Python ZoneInfo agreed with GNU date/glibc on all 352 UTC offset checks and on all 20 nominated local inverse checks (Python fold/round-trip construction vs independent libc evaluation of candidate offsets). GNU zdump independently enumerated discontinuities and both point engines agreed before and at them. Seven fixed zone/release pairs (13 available zone-release-year rows and one legitimately absent name), two real implementations; this is an oracle readiness result, not learning, generalization or E5.

| Zone year | Releases | Changed tested UTC offsets | Changed local inverses | Interpretation |
|---|---|---:|---:|---|
| Asunción 2025 | 2024b→2025a | 15 | 2 | Earlier repeated time became unique; earlier skipped time became valid |
| Coyhaique 2025 | 2025a→2025b | n/a | n/a | The named zone did not exist in 2025a; no implicit substitution |
| Santiago 2025 | 2025a→2025b | 0 | 0 | Neighbor control: its DST transitions remain |
| Tehran 1978 | 2025a→2025b | 5 | 2 | Half-hour reversal moved earlier; two old/new folds changed cardinality |
| Manila 1978 | 2024b→2025a | 14 | 2 | Old seasonal offsets removed; one gap and one fold disappear |
| Tokyo 2025 | Both adjacent pairs | 0 | 0 | No change observed |

These are fixed point counts, not independent observations or population rates. A UTC-only check is not a substitute for an inverse-local contract; e.g. Asunción local 2025-03-22 23:30 maps to two UTC instants in 2024b and one in 2025a. A place label that was not present may be a new concept, not just an offset error. These particular release changes were already described by IANA and are not a blind test family: [2025a NEWS](https://data.iana.org/time-zones/tzdb-2025a/NEWS), [2025b NEWS](https://data.iana.org/time-zones/tzdb-2025b/NEWS), [IANA source archive](https://data.iana.org/time-zones/releases/).

[Primary](p00/results/primary.json.xz.b64), [independent detached replay](p00/results/replay.json.xz.b64), [timings](p00/results/timings.txt). Raw SHA-256 `e8899a942a2dda479c02c6e109e7df1c01eb6f18f4e586d46404da1f35dfd834`, byte equal in two fresh workdirs. Wrapper wall 0.787/0.715s, CPU 0.597+0.169/0.569+0.137s. No process-tree peak RSS measured. For exact replay fetch the three `tzdataVERSION.tar.gz` files into a temp source directory as `VERSION.tgz` (hashes in script); create an empty compilation directory, then `timeout 75s python p00/check.py SOURCES EMPTY_DIR` under a 512 MiB AS cap.

Next freeze a genuinely metered learner with an acquired and version-pinned transition callable, not a copy of this terminal dump. Share a narrowly documented evidence API with ordinary incremental TZif/interval analysis (same availability, cost and cap), hold later-version terminal binaries behind the assessor, execute the upgraded rule on independently nominated UTC and local-inverse contracts. Retain unsupported repeated/gap controls and a no-observation/stale path. A direct full-release parser is a useful full-information reference, not a same-information rival if the bounded oracle exposes only release fragments.
