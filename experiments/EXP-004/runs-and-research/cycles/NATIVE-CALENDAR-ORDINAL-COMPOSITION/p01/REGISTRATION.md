# CAL-P01 | Typed Gregorian recurrence composition with 4,800-month audit
Scope: offline civil date recurrence, proleptic Gregorian, MONTHLY INTERVAL=1
and no local-time, TZID, exceptions, RRULE text parsing or real calendar account.
See [RFC 5545 3.3.10](https://www.rfc-editor.org/rfc/rfc5545.html#section-3.3.10).
Source authority and full-native comparator are real system dateutil 2.9.0; ordinary
native direct executes the complete visible rule. Dateutil API can query a range
starting before the first output, but no general RFC claim for mismatched DTSTART.
COUNT tasks require DTSTART itself be an actual valid selected occurrence; the
evaluator asserts this. Separate prior dev samples from 2015/2024 are not the
seven newly chosen boundary tasks.

Identify supplied weekday-index, signed day-of-month and signed ordinal roles
using only three actual isolated native role receipts from 1989/1995/1994.
Use them jointly without native full-rule feedback. Retest three fresh old
role queries. Compare typed intersection-first composition, ordinary full
native call, rank-before-filters, clip-before-rank, consume-empty-month-as-count,
and no-composition. Test four fixed combined rule sets including signed month
days, positive/negative positions, and empty month buckets. Audit the complete
4,800-month Gregorian weekday/month-length cycle (2000–2399) on each:
the 400-year interval has 146,097 days = 20,871 whole weeks. This is exhaustive
only for the four inner MONTHLY INTERVAL=1 contracts and their repeated
Gregorian patterns, not every recurrence, every horizon boundary or future
extensions. Independent evaluator uses weekday congruence, month-length formula
and ordinal indices rather than either datetime's weekday or dateutil.

Predeclare seven separate finite boundary tasks to test independent visible
windows, COUNT excluding empty months, leap-day century skip and valid anchors.
Do not treat a cropped visible window as the set over which to select BYSETPOS.
State exact lists and matches; empty yet correct is not refusal. No historical
DSH or personal calendar access. Costs: 3 real native development calls plus their
serialized receipt lengths, 19,200 inner evaluations in the independent scorer,
seven boundary cases and three old checks; native generation is separate from
acquisition. No equal cumulative CPU result unless measured. Two fixed worktrees,
90 s and 512 MiB each driver and scorer. Preserve negative or null. No E5.
