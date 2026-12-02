# CL-DEV-001 P0-A01 | End-to-end W00/W01 gate executed

2026-11-30 07:20:57 UTC. The user-specified [task](../../../CONTINUOUS-LEARNING-TASK.md) was verified on actual main `bd67a53b3eca75a4d50f5beb33e3b66115c4f3fe`. Actual PR #7 research head on entry was `bf301db5dea8bc3e172f73a40085f01240464a93`; synchronized into the research branch only at `2c595a75378ff0a72f25cd442926fc5d0e2a36f2` (five files byte-for-byte from exact upstream). No other branch or open PR merged. [Registration](PREREG.md) and measured implementation frozen `975842bcd46903ae8abdde456c149a332154b13e`, tree `03b8b1924ec865304ac0e2440885d42a3dc8f6cc`. Raw logs and [independent recomputation](results/audit.json) preserved. This gate does not establish growth yet.

## Actual control results

| Control | Before recovery | Independent terminal exact / wrong / withheld | Cumulative units (with shared prefix) |
| --- | --- | --- | ---: |
| Positive | unique typed relation formed | 8/0/0 | 62/112 |
| Wrong candidate (forced judge calibration) | actual rejected reverse rule submitted on correct data lineage | 4/4/0 | 63/112 |
| Wrong dependency | release blocked before app; revoke and read back known-good bytes | 8/0/0 after rollback | 67/112 |
| Wrong version | same, with distinct version guard | 8/0/0 after rollback | 67/112 |
| Wrong origin | same, with distinct source guard | 8/0/0 after rollback | 67/112 |
| Budget stop | fitting completed, first execution was charged; second was denied | 0/0/8; no judge invocation | 47/47 |

Positive and fallback outputs include all four positive and all four negative cases. Metadata controls are **three rejected releases**, not 24 individually executed requests; separately record actual fallback. Budget generated one diagnostic partial Boolean but did not release it or run the scorer. The refusal count denotes total held-out opportunities not executed/published. Wrong-candidate deliberately bypasses selection for scorer calibration, not evidence the learned rule was wrong. Its four misses were returned by actual independent SQL execution; all four withheld positives became wrong.

The fit capsule requests two separately paid Boolean examples, tests four directions for the actual legal source facts, and returns chosen expression plus all candidates, predictions and disagreement witnesses. Controller constructs a versioned executable including interface/domain, initial byte digest, dependency, contract ID, evidence, rejected example and lineage. All fits began from exactly the one 255-byte source snapshot, SHA-256 `efd387eb27246912f95f777c91c2dda24fb473e5fa1c06db3ad834b50d8014b4`. Restore of each rejected release reproduced the actual 726-byte valid fitted runtime. Application sees only primitives plus the candidate, fixed questions and probe path, never supervisory labels or scores. All six fit capsules and six applications got ENOENT for a real unmounted host marker. Each actual terminal capsule explicitly requested correctness and got a literal refusal, no grading contents. Only host SQLite receives full outputs after release. The independent analysis reconstructs all four fits, source/ability identity and event-by-event debit sequence from primitive facts without importing learner or runtime SQL.

## Cost, hard limits and audit scope

Shared source observation 16 + save 1 counted once in actual work, 17 attributed to each arm's equal-information trajectory. Subsequent granted units sum 271 (actual shared-plus-arm total 288; sum of fair virtual per-arm totals 373 double-counts the shared prefix five extra times). For the positive end-to-end path: 16 source, 2 teacher, 4 candidate search, 8 estimation, 9 validation (8 fit + 1 release), 1 formation, 2 saves, 2 restores, 1 maintenance manifest check, 1 feedback-denial handling, 8 execution, 8 terminal scoring. Wrong metadata paths additionally record failed check, revocation, actual rollback and revalidation. Budget path requests two more units than allowed; neither debit granted. These are logical accounting atoms, not physical equivalencies. No mutation cost beyond manifest check and actual rollback; no invented estimates for a changed dependency graph. Per-arm data in [audit](results/audit.json): e.g. 981 isolated input bytes read each, 1,707 snapshot bytes including common source for positive or 3,159 for rejected/recovered version/source/dependency; IPC totals per actual run 4,639 bytes in / 12,098 out. One real shared source acquisition per run.

Debian 13 x86_64, Python 3.12.14 parent, 3.13.5 child, bubblewrap 0.12.0. Original 0.397s wall / 0.070s CPU; detached replay 0.332s / 0.057s. Aggregate parent high water 14,080/13,952 KiB and max child 9,564/9,420 KiB, not simultaneous process-tree RSS. Trace includes per-arm wall/CPU observations and cumulative high-water RSS (do not interpret as isolated per-arm peaks). 12 children each against 65s overall and 2s CPU/256 MiB per child. One execution plus one replay, both zero exit/stderr; separate recomputation matched. No new paid service. Actual command and digests in [reproduction](REPRODUCE.md) and [run record](results/run-status.txt).

## Historical RA coverage and live competing explanations

| Prior defect or requirement | Covered by this driver | Still open |
| --- | --- | --- |
| Hidden generator answer passed as solved | selection from actual eight candidate evaluations on the paid tape; truth and scored rows only in judge | no original RA synthesis language or cross-family test |
| No actual trajectories or lineage | raw chosen/rejected assessments, paid receipts, two immutable digests and restored execution | external confirmation/authentication beyond this release gate |
| Lesson and terminal feedback pooled | two explicit legal lessons; terminal feedback request rejected; no hidden data mount | broader leakage surface across future modules |
| Budget reset each test | demonstrated end-to-end cap reached even though phases separately fit | unit transfer and financial resource conversion under change |
| Fixed pool, same-source and equivalent macro | same initial source/cap inherited except explicit cap-control arm, one fixed grammar common | equivalent macro/inline causal test and adaptive generation not run |
| MDL overlap/unequal capacity | outside this fixture; no MDL numbers | RA-1/RA-2 new family correction, MDL/coverage fairness still required |
| Missing full cost | shown for actual fit/validation/exec and real reject/restore paths in fixture | full lifecycle prices under graph updates and independent comparison |

Ordinary joins and tight admission checks can explain this gate. No positive claims about TDSI-specific advantage, W00 historical closure, independent semantic family, or E3–E5. Next principal release tests a moving environment from an admitted callable old state, with independent preregistered downstream truth, matched incremental ordinary, complete revalidation and a savings-only vs spend intervention. Chinook C25 is a separate bounded diagnostic, not an alternate way to pass this gate.
