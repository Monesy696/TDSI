# C20 | An authenticated scope can omit a changed dependency

2026-11-30 UTC. [Freeze registration](PREREG.md) at `851a17444d27f0f8b81e9a9e09828d9196f3bf5a`; tree `dbb899edee2c0a72a6d19a3c2d0409d70b47aa5a`. Prior C19 result `721db7d5a964c6d15ec685b27f5cc14304bfe223`; upstream main `a47831495bfb14774e5e14147227c56136b41bea`. Three authored matched worlds, two release epochs with three isolated terminal checkpoints, 64 fixed routine calls and 32 chart goals per checkpoint. Learners restore the prior C17 result and current persisted state, see only paid observations (including an authenticated but explicitly nonexhaustive scope), and receive no terminal answers or marks. [Independent programmatic recomputation](results/audit.json) checks all outcomes, fits, cap enforcement, observations, writes and phase transitions; not independent personnel or external confirmation.

## Executed results

Final columns show exact / wrong / refused, not coverage conditional on answering. Costs are cumulative across the two releases, on the same ceiling of 48 simulator credits. The first terminal, before further learning, answered 64 routine and refused all 32 chart goals in every trajectory.

| World | Policy | Validation | Exploratory observations | Routine /64 | New goals /32 |
| --- | --- | ---: | ---: | ---: | ---: |
| Complete in fact | Blind | 12 | 32 | 64/0/0 | 24/0/8 |
| Complete in fact | Two probes, then reuse | 16 | 32 | 64/0/0 | 24/0/8 |
| Complete in fact | Verified only | 16 | 32 | 24/0/40 | 8/0/24 |
| Complete in fact | Full ordinary | 32 | 16 | 64/0/0 | 12/0/20 |
| Omission hit by probe | Blind | 12 | 32 | 60/4/0 | 24/0/8 |
| Omission hit by probe | Two probes, then reuse | 32 | 16 | 56/0/8 | 10/0/22 |
| Omission hit by probe | Verified only | 32 | 16 | 56/0/8 | 10/0/22 |
| Omission hit by probe | Full ordinary | 32 | 16 | 64/0/0 | 12/0/20 |
| Omission missed by probes | Blind | 12 | 32 | 60/4/0 | 22/2/8 |
| Omission missed by probes | Two probes, then reuse | 16 | 32 | 60/4/0 | 22/2/8 |
| Omission missed by probes | Verified only | 16 | 32 | 24/0/40 | 8/0/24 |
| Omission missed by probes | Full ordinary | 32 | 16 | 64/0/0 | 12/0/20 |

New goals at v1: blind 12 clean/caught, 11 correct and one wrong missed; sampled 12 clean, seven caught, 11 correct and one wrong missed; verified 4 clean/missed, 7 caught; fresh 8. Verified-only learned six valid chart operators in clean/missed at v2, but could execute only eight joined goals and lost three previously executable goals as the validated rows moved. The underlying extra chart labels are real; end-to-end safe growth is not synonymous with chart count. Two predeclared nonconforming charters still fail certification. No arm ever dropped below its protected eight exploratory units in either epoch. When a probe hit an omission, the two already spent metadata credits left two of sixteen entries unchecked in both sampled policies; even with correct detection, full direct verification dominated their coverage at equal cost and same legal exploratory budget in that world. The four incorrect routine calls reflect one changed cell with four contexts, not four independently missed events.

## Identifiability and decision

Clean and missed worlds returned byte-equivalent logical paid observations, persisted updates and terminal replies for each scoped arm. Outside-scope omitted cell (3,3) has different correct answers at both release checkpoints. A deterministic procedure on the common transcript cannot output different values, and randomization with a shared law cannot yield a guarantee either. Authentication certifies a statement's origin, not that the complement is unchanged. No probability of omission or population risk is estimated by three purposively constructed worlds. A strong ordinary full verifier is the default here if complete current coverage must be guaranteed. Loss of coverage under conservative refusal and extra chart acquisition must not be reported as risk-free net growth. Broader results might require a proof-producing domain transition that makes untouched relations invariant, or changing the completion contract; this experiment gives no permission to claim either exists.

Next we stop making variants of the same 4×4 table and move to a distinct typed relation task family with state persistence and explicit dependency/representation change. Full revalidation remains the control; hold unknown relational targets outside decision input. This cycle is a bounded trust/observability side check, not a solution to historical RA measurement, broad autonomy, E3, or E5. Preserve C19's conditional gain under exhaustive scope.

## Resource and self-check

Debian 13 x86_64, Python 3.12.14 controller, Python 3.13.5 isolated child, bubblewrap 0.12.0. Original 1.456 s wall, 0.296 s CPU; detached replay 1.407 s wall, 0.251 s CPU; 60 isolated processes each. Parent RSS high-water 13,952 KiB, child maximum 9,924/9,852 KiB, not aggregated simultaneous peaks; log gives IPC and per-arm snapshot bytes/call counts. No costs charged to paid compute. Existing C17 provenance is integrity-checked, not an initial training-cost comparison. No divergences or corrections; compressed raw outputs and SHA-256 are in [results](results/). Terminal holds only the fixed contract and sanitized runtime, not prior observation history. Wrong values from the intentionally speculative arms are outcomes, not removed records. Compare same evidence to isolate the refusal rule and equal ceilings to assess cost-policy choices.
