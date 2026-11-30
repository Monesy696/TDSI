# D1 first runtime: outputs preserved, primary strategy inference withheld

2026-11-30 UTC, Debian 13 cloud x86_64; controller Python 3.12.14 / SQLite 3.53.1, W00 child Python 3.13.5. Frozen runtime `a4330470402e3ea9293c5dc17a06a937df90149b`, tree `c96bad69a8a8042378977c22977a768f0ec85cfd`; published main `42a7717dc8f18a3ee9dc82605b317c7cbe73fd93`. Initial ratio snapshot `df92f57146269f4b990eda4f015ee9e94673679a04cd2fa65e3a2eb08a0831f8`. Primary, fresh Git worktree replay, and independent source/ledger audit exited 0. Each execution dispatched 112 W00 workers. Outer wall 4.045 / 4.132 s, controller CPU 0.509 / 0.473 s, in-worker script CPU sums 0.278 / 0.269 s (not whole-tree times).

**Block the first primary inference.** In the always-absent world, the frozen candidate spent its reserve on early A even though both complements were known unavailable. The ordinary and zero-reserve arms correctly spent on three immediate witnesses. Both candidate implementations with reservation spent one allowance on A, giving up one qualified immediate capability. Checking the trace and kernel shows the defect: a superset such as `{A, I0}` inherits the immediate benefit of `I0` without checking whether A is necessary. Eligibility then saw an expiring zero-immediate-value A associated with a positive-looking group. The target policy requires minimal helpful proof combinations; the observed extra purchase is not a valid test of the intended quota. The same defect can use a refresh to justify an unrelated receipt. This is an actual run-path defect, not a negative scientific result to remove or an excuse to reroll the true regret world.

| Authored world | candidate | ordinary | no-index | no-reserve |
| --- | ---: | ---: | ---: | ---: |
| Always absent | 2 | 3 | 2 | 3 |
| Ambiguous | 3 | 3 | 3 | 3 |
| Long | 4 | 4 | 4 | 3 |
| On time | 4 | 4 | 4 | 3 |
| Regret | 2 | 3 | 2 | 3 |
| Revoked then refresh | 3 | 3 | 3 | 3 |
| Same stage | 3 | 3 | 3 | 3 |

These are recorded diagnostic counts, not accepted primary conclusions. All old calls passed and no mistaken predictions were measured after any needed revalidation, but that does not repair policy validity. The raw archive includes actual three-phase meter receipts, old callable outputs, whole submitted state, logical caps, opens and closed menus, and both isolated repetitions. Preserve it for audit. The rows in the table are closed deterministic control worlds, not a population for p-values. The distinct D2 family remains unopened.

**Correction gate:** Freeze an explicit necessity condition per supported effect before rerunning; absence control must never reserve an unrelated witness. Add a regression with A plus an immediate result and with an unrelated witness plus renewal. Keep ordinary unchanged, do not retune probabilities, costs, task score, budgets or seeds to improve the candidate. Rerun the same authored controls for comparability, and use unopened D2 for the real independence boundary. Report actual reasonable regret or negative margins after correction even if still present.

**Reproduction of first runtime:** Check out the frozen SHA in each of two separate Git worktrees. In each run `PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1 timeout 45s python experiments/EXP-004/runs-and-research/cycles/CL-DELAYED-EVIDENCE/main_lab.py` with `ulimit -v 524288; ulimit -f 4096`. Save JSON outputs; run `python recompute_D1.py primary.json replay.json ../CL-SHARED-OBSERVATION` from this report directory. The archives use `cat primary.json.gz.b64.part* | base64 -d | gzip -cd` (likewise replay); then verify `SHA256SUMS`. Main inference remains withheld by design.
