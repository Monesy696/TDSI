# TZ-TOPO-P0: independent offset corpus and exact direct-route feasibility

**2026-12-01 UTC, prospective development gate only.** Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93, freeze 1e3760b7a3feef4a1204e160cb5b0a12ad30b675. Debian 13 x86_64, system Python 3.13.5 and GNU zdump/glibc 2.41-12+deb13u5, installed IANA tzdata 2026c. Collection from actual installed public authority; no live schedule, new expense, policy comparisons, or formal E5.

**New independently sourced structure.** The zone1970 table identifies 312 geographic zones. Hash-only selection chose 89 for the 2013–2020 development range and did not open the remaining 223 zone files. Their names are hashed for reproducibility, not cryptographically hidden from the public or guaranteed sealed by an external person. The source name-table SHA is 77b5e45415fa684fcc42de3421a6b0f15cc9b2c137f258083850346e8f76eea8, remaining name-cohort digest 5b25611bed2b9bb2f10c9275d2862b8f048e389ddc2ca3294c4c28e58f7ecac8. Raw includes each read file SHA, explicit event, before/after offset and byte quantities.

Across 712 zone-years, GNU transition enumeration gives 545 actual UTC offset changes, 272 increases and 273 decreases. All are explicit in the local binary TZif for this scope and agree independently with ZoneInfo at t−1 and t; the explicit-offset reader checks no omitted interior explicit changes. There are **258 zone-years across 35 zones** with identical January boundary offset but nonempty interior changes. The number is descriptive, not independent samples or a new model performance statistic. This cohort had no sub-hour or ≥2-hour changes; do not infer those behaviors for further cohorts. Offset increases induce a local label gap and decreases a repeat under the adjacent offset contract; no ambiguity resolver or held application was executed in this preflight.

**Strong conventional baseline measurement.** Direct native interval query provides complete transition receipts in many scopes on its own. Fixed-year 2016 stdout is 24/37/110 B (min/median/max), fitting 88/89 zones at 96 B. For eight years GNU compact stdout is 27/40/578 B and fits 53/89, 56/89 and 63/89 at 96,192,384 B respectively. Full TZif size is 150/1,025/3,844 B and fits 0,7,23 of 89 at the same thresholds. The byte table is descriptive, not hard budget policy results, and does not prove a lower bound; compressed direct intervals, combined requests, and trusted reusable standard parse/certificates must remain in the ordinary comparison. Comparing only against complete TZif reads would misstate the problem.

**Proceed/stop rule.** Reject an annual single-zone experiment that wins only because it ignored cheap complete native information. Next qualifying gate is a coupled native mapping task (multiple zones, legitimate multiple unsettled overlapping scoped intervals, and independent held local-label inverse/gap/fold contracts). Only register a comparative run if at least two affordable, legally different evidence-acquisition routes actually appear under the same declared menu, and using earlier verified interval artifacts plus genuine observed discrepancies can produce and test an additional standalone callable. Both sides may request actual compressed/targeted direct evidence, cache and share persistent scope. Target scoring, graph shape and dependency need must be independent of choosing a winning arm. An external reviewer would be needed for genuinely independent held-out confirmation; this gate does not qualify.

The freeze landed before execution. First Git read immediately after the update returned HTTP 503; fresh remote branch/PR checks and matching commit parent/tree confirmed publication without another write. Primary raw 58,486 bytes SHA-256 4def1ae98e542338d8218f753929da3404c300913dda60e15cb7a55af8d27548; separate audit SHA-256 afcc77ae175e477fac8fc6554b7c98ebf2aecf82416c23bf4fd73bd906492bef. Both detached outputs byte-identical. Primary and audit wall 0.32/0.03 s; detached 0.28/0.02 s. No target task comparison yet.

Reproduce from the freeze using pinned input hashes and like system tools:
```sh
P=experiments/EXP-004/runs-and-research/cycles/CL-INDEPENDENT-ACQUISITION-TOPOLOGY
export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
ulimit -v 524288
timeout 90s /usr/bin/python3 "$P/preflight.py" > /tmp/tz-top.raw.json
timeout 90s /usr/bin/python3 "$P/audit.py" /tmp/tz-top.raw.json > /tmp/tz-top.audit.json
sha256sum /tmp/tz-top.raw.json /tmp/tz-top.audit.json
```
The primary result commit stores the raw JSON as xz plus base64. Decode with base64 -d then xz -d.
