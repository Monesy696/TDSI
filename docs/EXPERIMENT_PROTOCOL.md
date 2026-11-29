# EXP-001 pilot and confirmation protocol

## 1. Research question

Does explicit node authorization and version/dependency-aware revocation improve verified growth beyond ordinary persistent skills and context-aware reliability? H1: lowers total resource cost while maintaining accuracy. H2: increases independently verified capability at a fixed inference budget. H3 (open-ended self-growth) is outside this experiment. A positive pilot is not a demonstration of H3. A null/negative pilot is informative.

## 2. Implemented world, common DSL and learning

- Domain: integers modulo 97, functions Z/97Z → Z/97Z.
- Primitive actions: step (x+1), jump (x+3), double (2x), neg (-x), square (x²), all mod 97. At drift, only actual step changes from +1 to +2; the external target remains canonical. Each arm receives the same world and version information. No neural network.
- Tasks generated from reference compositions: 8 base templates, repeated twice in stable phase; 8 novel templates; 16 drift tasks revisit base and novel. 40 per seed/arm; ordering shuffled by seed identically for each arm.
- Input examples: 4 seeded discovery cases, 8 fixed disjoint validation anchors, remaining 85 held-out inputs. Reference implementation separate from the actual primitive implementation; hidden evaluator checks all remaining inputs for each accepted program and never sends feedback to learning. Shared executor is a limitation; independent implementation audit needed. Input separation does not prevent overlap between different task instances; the fixed hidden probe templates are not a cryptographically sequestered benchmark.
- Candidate generator shared: enumerate sequences of length 1–3 over eligible primitives and macro IDs. Candidate is checked against train, then validation. Persistent library cap 24 nodes; stored code is a macro DAG with frozen references. Promotion if a ≥2-symbol program passes validation and has no already-active duplicate validation signature. Signature collisions are possible. Same library cap and generator for B/C/D.
- A macro expansion still evaluates all underlying primitive operations. Compression measured primarily as search grammar shortening, not physical computation elimination. Recursion through earlier node IDs prevents cyclic references.

## 3. Node and trust

Node u = (id, F, B, E, D, v, context, status). F program; B explicit input domain; E latest observed distinct validation input outcomes; D dependencies including primitive versions and referenced macro IDs; v immutable node revision (repair creates a new ID); status TAU or LAU.

For s successful and f failed distinct validation inputs, the prototype applies Beta(1+s,1+f) as a reliability heuristic. q = 5th percentile; q >= 0.70 and the applicability/authorization conditions are required for C/D library availability. For eight successes with no failure, q = 0.05^(1/9) ≈ 0.717. Beta conjugacy is exact for IID stationary Bernoulli data; here examples are deterministic and shared anchors are not IID. Thus q is NOT a calibrated probability of generalization or a formal confidence guarantee. Audits overwrite repeat evidence rather than treating the same anchors as new independent samples.

D adds version-aware authorization, transitive invalidation and dependency gates. C resets context-specific evidence after drift, audits its library and reauthorizes based on anchor results. D carries evidence for unaffected dependencies conditional on visible, reliable version notices; that assumption must be tested. LAU in this prototype means retained revoked nodes; repair is new candidate search, not general restoration of all dependent abstractions. No arbitrary self-modification.

## 4. Experimental arms

| Arm | Mechanism |
|---|---|
| A | primitive-only search; no persistent macro library |
| B | same search plus reusable recursive macros |
| C | B plus contextual reliability and periodic audits (every 6 task ticks), context reset on drift |
| D | C-like audits and reliability plus explicit version/dependency-aware revocation, selective evidence transfer, ancestor authorization and deferred invalid-dependency audits |

C and D differ in a bundle of policies, so this is not identification of an individual mechanism. D has a structural benefit under announced versions; a stronger dependency-aware caching/verification baseline is necessary for the confirmation experiment. A/B differences test persistent macro use, not trust alone.

## 5. Budgets and metrics

Pilot executed 20 paired seeds (0..19). Task cap 1,800 logical work units and per-probe cap 650, independently for every arm. Each search candidate, train/validation/audit case, primitive execution, macro expansion, store/dedup, library/policy scan, context reset, dependency/version check, revoke and defer-audit charge work units. These units are a deliberately simple proxy; they do not represent FLOPs or full physical energy/time/memory. Beta calculation, Python allocation and instrumentation are not individually charged, and validation-evaluator cost is logged separately. Wall time is also logged, including probes. Equal caps and same tasks do not guarantee equal actual total expenditure.

Probe: 12 fixed templates, four checkpoints (initial, stable, novel, drift). Clone agent independently per probe, with no learning or feedback. Two probe templates have five primitive operations and do not occur as training templates. They are template-level holdouts, not guaranteed unique semantic functions. Score is number with all unseen input cases correct. Growth efficiency per 1,000 logical units = 1,000 × (pre-drift probe score − initial probe score) / growth work through novel phase; the environment is unchanged. Do not compare post-drift with initial as if worlds were identical. Drift recovery is separate. Report both accuracy and resource usage, not only node count.

## 6. Pilot outcomes and limitations

See `results/pilot/REPORT.md`. No claim of statistical significance or generalization. Seeds vary order and inputs but use the same small deterministic task family. Repeated tasks and probes are correlated. No fixed cumulative-budget experiment, calibration on an external task distribution, genuinely unseen representation formation, autonomous goals, neural plasticity, or distributed growth yet.

## 7. Confirmation experiment EXP-001-R1 (proposed, not run)

Freeze and publish protocol before results. Independent reviewer supplies new task generators and held-out task families; separate development/pilot/confirm seed partitions. Include stationary, observed drift, hidden drift, partial compensation, and severe drift conditions. Use identical cumulative budgets, independent probe budgets and caps on model calls, search, memory, validation; include real CPU time and memory. Predefine fixed work checkpoints and evaluate accuracy–cost frontier at those checkpoints. Strengthen C with state-of-the-art cache and adaptive verification policies, and compare D without each mechanism (dependency revocation, selective evidence transfer, gating, LAU). If C gains the same functionality through equivalent policy, credit the mechanism rather than claim novel mathematics.

Primary endpoint: paired difference in independently verified transfer-probe coverage at predeclared equal cumulative budget; secondary: maintenance-adjusted total work at fixed coverage, accuracy, recovery speed, old ability retention, calibration (Brier score plus reliability bins on independent cases), false authorizations, and archive overhead. Define a minimally useful effect jointly before test; choose sample size from independent pilot variance and desired power; pair seeds across arms; report paired effect sizes/intervals across task families, not pseudoreplicated inputs. Preserve failures and cost. Predefine falsification: no reproducible benefit relative to strong C or ablations after accounting for all overhead; increased unsafe/incorrect authorizations; only repeat-task caching with no transfer. Use this evidence to narrow or revise TDSI rather than move goalposts.

## 8. Commands and provenance

```sh
python -m unittest discover -s tests -v
python -m tdsi.experiment --seeds 20 --budget 1800 --probe-budget 650 --out results/reproduction
```

`config.json` stores seeds and SHA-256 of code. `tasks.csv` stores search results and per-category costs. `checkpoints.csv` stores probe counts. `events.jsonl` records promotions, audits, revocations, deferrals, budget exhaustion. `states.json` contains final serialized graph and evidence for all seed/arm runs. `timing.csv` captures real wall time (not deterministic). Archived v0 is retained, not silently overwritten.
