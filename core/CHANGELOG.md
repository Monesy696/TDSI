# Changelog

## v0.1.1 — experimental checkpoint

- Corrected dependency authorization: composite nodes require authorized ancestors, affected nodes lose authorization after version changes, and invalid dependency audits can be deferred.
- Made context reset and revocation budget charges precede state mutation, so a budget interruption can be retried.
- Added two tests covering budget interruption and resume (10 passing tests total).
- Corrected primary growth efficiency to compare initial and pre-drift probes in the same world; report post-drift performance separately. Added unseen-template probe counters.
- Reran unchanged 20-seed and task/probe cap configuration. Preserved earlier run rather than replacing history. Documented actual results including null findings.
- Added research handoff, decision log, protocol and open questions.

## v0.1.0 — historical executable draft

- Symbolic finite-domain DSL, four baseline arms, Beta posterior lower quantile, dependency graph, persistent macro library, hidden evaluator.
- First actual pilot, 8 tests; archived raw result in `results/archive/pilot_v0/`. Its old final-growth statistic conflated drift with growth; not a formal result.

Version numbers here track software changes. TDSI 4.x refers to conceptual versions in the discussion, not these code releases. Local Git commits reflect actual creation order and are not retroactively dated as past theory discussions.
