# CAL-P02: authorized recurrence phase is not covered by the inner period

**Reviewed development E2 | 2026-12-01 UTC | PR #7 only.** Corrected run freeze 88be0a57e7316eead863a6b59c9557b59170929f; main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93. Cloud Debian 13 x86_64, system Python 3.13.5 and python-dateutil 2.9.0. No personal calendars, paid resources or external E5.

| Contract | Correct reuse and ordinary native, exact | Wrong when outer phase wraps at 4800 | Wrong with stale authorization anchor |
|--|--:|--:|--:|
| Divisor 3 | 4,818 / 4,818 | 0 | 3,168 |
| Step 7 | 33,604 / 33,604 | 8,172 | 9,516 |
| Step 7 with new anchor | 33,604 / 33,604 | 8,147 | 9,516 |
| Step 11 with signed monthdays | 52,804 / 52,804 | 8,733 | 9,602 |
| Eight separate range/COUNT outputs | 8 / 8 | 5 / 8 | 2 / 8 |

The phased table reuse and the mature native ordinary baseline retain the divisor control and pass all three previously unserved fixed nondivisor contracts. The unphased reuse control also retains the divisor, but passes none of three. The invalid stale anchor passes none, and small empty COUNT views by themselves do not expose its defect. Wrong masks are wrong outputs rather than refusal counts; there are no designed refusal arms here. These are scope outcomes, not 124,830 independent draws.

The representation is layered: the CAL-P01 monthly weekday/day/rank subroutine repeats after 4,800 months. The phase is a separate congruence in absolute month coordinates and must bind to the actual DTSTART. When both repeat, the lcm is sufficient after the DTSTART floor, not necessarily minimal; finite COUNT and visibility remain separate from this periodicity. After crossing the boundary, switching only the 7-month anchor moved the expected two outputs from Mar 30 / Oct 31, 2401 to Apr 30 / Nov 30, 2401. Independent audit steps allowed months using an ordinary calendar set/rank implementation rather than modulo, does not read the artifacts used by candidate learning, and slices COUNT before the date view. It verifies all monthly masks, native comparison outputs and the eight views.

Actual cost: verified/decompressed 652,070 bytes from a 5,698-byte base64 archive; two selected lookup tables serialize to 98,646 canonical JSON bytes, not a memory/RSS claim. Three historic paid learning observations and zero new; candidate 16,009 reads across four full scopes; native 4 full calls and 8 view calls, 20,037 yields in the four full calls. The two approaches do not have a measured equal-total-cost superiority claim. Total process wall seconds primary 0.34 / audit 0.22; detached replay 0.30 / audit 0.21. Per-view enumeration counters are in raw. This shows scoped executable reuse, not autonomous discovery of the phase grammar, an independently superior algorithm, or a causal budget reinvestment effect. The recurrence line is closed after these scoped tests.

Integrity correction: first public freeze a4599c3ad72c2370a739bafcd93d98f469bf1c0d hit a fixture coverage IndexError before writing raw rows (a divisor view exceeded the summary padding). Kept the log and zero-byte raw checksum in [recovery](p02/RECOVERY.md), extended the producer/auditor range to cover the unchanged frozen views, then refroze. Corrected primary and detached run matched byte-for-byte at 1,535,898 bytes, SHA-256 ec9c0263a82d1ad0ad3cf08aa88fe6fb247f288c035b1c3c86b2b89e4a512e17, audit SHA-256 0e7c97185c91615220fbbf7b8efd60155dc5bb98bf0bfd61e6e44c1279f15873. Independent code audit, not independent external review.

Run from the corrected source freeze. Use the result commit to read the published payloads:
```sh
P=experiments/EXP-004/runs-and-research/cycles/NATIVE-CALENDAR-ORDINAL-COMPOSITION/p02
LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 /usr/bin/python3 "$P/trial.py" > /tmp/cal-p02.raw.json
/usr/bin/python3 "$P/audit.py" /tmp/cal-p02.raw.json > /tmp/cal-p02.audit.json
git show "e0cc47a24d9174ad68311b49d8ba53c26b249315:$P/results/primary.json.xz.b64" | base64 -d | xz -d > /tmp/cal-p02.published.json
cmp /tmp/cal-p02.published.json /tmp/cal-p02.raw.json
git show "e0cc47a24d9174ad68311b49d8ba53c26b249315:$P/results/audit.json" | cmp - /tmp/cal-p02.audit.json
sha256sum /tmp/cal-p02{.raw,.audit}.json
```

Next: do not extend this sample merely to accumulate passing examples. Check whether an actual late semantic witness can buy executable new partial-function domain capability from real symbolic cancellation, under the same cumulative cap and ordinary exact-domain comparator.
