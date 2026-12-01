# PYPI-P01 | Real arrival clocks were measurable; the frozen fitting gate failed
2026-12-01 UTC, managed Linux x86_64, Python 3.12.14 and packaging 26.4; distinct matching code uses pip 26.2.2 vendored packaging for Requires-Python and independent suffix parsing. Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93, public freeze 182ca270a04a577e95448d37ce0a8ec37222bbde. [Registration](p01/REGISTRATION.md) · [Exact non-winning and winning outputs](p01/results/primary.json.xz.b64) · [Independent recomputation](p01/results/audit.json).

[PyPI's Simple API](https://docs.pypi.org/api/index-api/) reported timestamps and hashes for actual surviving artifacts. Two successful official metadata GETs collected 5,295,728 bytes. No distribution file downloaded, verified, installed or executed. The cohort is 30 original stable releases (22 NumPy, 8 Pillow) from 2024–2025 after reserving NumPy 2.2.2. The 1,861 eligible-window **file receipt rows** preserve exact filename, timestamp, Requires-Python, yank flag, hash and size including nonmatches. They are not 1,861 independent release trials.

| Project/split | Releases | Both recorded profiles within 300 s | Pair recorded, but late | Absent pair |
|---|---:|---:|---:|---:|
| NumPy train | 17 | 0 | 17 | 0 |
| NumPy later holdout | 5 | 4 | 1 | 0 |
| Pillow train | 6 | 6 | 0 | 0 |
| Pillow later holdout | 2 | 2 | 0 | 0 |
| Total train | 23 | 6 | 17 | 0 |
| Total later holdout | 7 | 6 | 1 | 0 |

The minimum of three late releases in each split failed in the later split (one, not three). **No model fitted, no policy comparison, no post-result deadline widening, no new learned ability.** The shift is descriptive in this small selected cohort (not a causal change-point finding). The frozen 1-hour secondary count was 29/30, not an alternate gate. Eventual recorded pair for all 30. Applying current yanks instead of replaying recorded upload flags alters at least one 300-second matching result in one NumPy release; historic yank timestamps and already deleted files are not observed. Exact missing/late separation is limited to surviving recorded files. No assumption of public availability at the upload instant or platform installability beyond bounded predicates.

The deterministic artifact selector's exact names, hashes, timestamps and refusal states all match independent parsing and deadlines. Raw input includes no code bodies. Selection scope is CPython 3.12.9 exact ABI Windows x86-64/glibc 2.28 Linux; not all pip dependency rules. No unparsed records had a timestamp in 2024–2025; 34 NumPy and 842 Pillow historical/other names unparsed overall, no parsed surviving file missing upload-time in source rollup selection. The auditor verified entire body SHAs and independently extracted the exact cohort in the actual run; complete mutable index bodies are not added to Git. Exact compact extraction includes all cohort receipt rows, unparsed and missing-name lists plus all-release times and counts, so offline outcome verification does not require recontacting PyPI.

Source receipts (server Date UTC December 1, 2026; exact headers in extraction):
- [NumPy](https://pypi.org/simple/numpy/), 07:32:40, serial 43700614, 4,364 entries, 2,876,128 B SHA256 2d710ebd0af55bdb78f11e290c536ac0edc491fb21d7a3340c7449be1adce9d9.
- [Pillow](https://pypi.org/simple/pillow/), 07:32:47, serial 42342064, 3,910 entries, 2,419,600 B SHA256 e02f23afb930fd0986e3b6c56f59bf9d4a7727779fd3bf3d7d3f0533a6be60b7.
- Reopened 372,444-byte receipt SHA256 3d9b8570a66077f3e3c8adf57669cd1d82bc8b779e6be1a57c594ff2c915a6af. Whole raw output SHA256 be95d6515a9199e9cac642dbb95cdcde4ef75687637a7609e733e8def5166966 (34,036 B; byte-identical offline detached replay); audit a10bda286478c1d1d8acddc7103c17d34e0f615b179605442855cc6f7f967423. Actual process real/user/sys s: acquisition 14.23/.27/.06, offline replay .17/.16/.01, audit .14/.12/.02.

Reproduce with this directory checked out, from frozen code and published fields:
```sh
cat p01/results/receipts-part[0-9]* | base64 -d | xz -dc > /tmp/pypi-receipt.json
python p01/trial.py replay /tmp/pypi-receipt.json /tmp/pypi-results.json
python p01/audit.py /tmp/pypi-receipt.json /tmp/pypi-results.json
```
Optional last audit argument is a directory containing the original Simple JSON bodies (recorded hashes above); `acquire` issues two requests to the mutable index and is not an exact historical snapshot re-fetch.

Next do not fit or expand this cohort. To progress CL-DELAYED's open question, seek a genuinely different source with historical observation timestamps/censoring known and at least one legally executable downstream artifact task; if observations at deadlines cannot support strong policy contrast, work on an independent capability question rather than cherry-pick another cutoff.
