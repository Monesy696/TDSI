# CAL-P02 measurement recovery

Original source freeze: a4599c3ad72c2370a739bafcd93d98f469bf1c0d. First primary stopped with IndexError before writing any raw row (0 bytes, SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855; the original zero-byte stdout is represented by this record). Audits and detached replay did not run. See results/failed-first-primary.time (private checkout prefix removed).

A fixed divisor view ends in 2402, outside anchor year 2001 + 400-year joint period + two months. Both independent implementations now explicitly include the half-open upper bound of all already-frozen views, using respective date-index paths. Fixture, scoring, rules, hypotheses and fixed observations are unchanged. One implementation-recovery replay from the corrected freeze; no subsequent repair loop for effects.
