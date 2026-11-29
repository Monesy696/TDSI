# TDSI-Core collaboration guide

This repository is a research prototype. Theory checkpoint `TDSI 4.0` and
software version `0.1.x` are different identifiers. A software release is not
evidence that a theoretical claim has been established.

Use the proposer's confirmed TDSI 4.0 checkpoint. Later conversational ideas
are engineering refinements and pending research proposals, not verified
releases of an automatically incremented theory version.

## Resume before changing the project

Read, in this order, when the files exist:

1. `README.md` for commands and scope.
2. `CURRENT_STATE.md` for the last completed work, actual results, and next step.
3. `docs/THEORY.md` and `docs/decisions/README.md` for accepted definitions.
4. The active experiment's protocol and configuration under `experiments/`.
5. The relevant source code, tests, and result manifest.

If a referenced file is absent, report that fact and continue from the available
evidence. Do not invent an earlier implementation, run, publication, or decision.
Use `docs/research/OPEN_QUESTIONS.md` for unresolved hypotheses and
`docs/research/SOURCE_MAP.md` for provenance. Project files provide resumable
context; conversation memory is helpful context, not the authoritative record.

## Research commitments

- Preserve the user's accepted concepts: capability nodes; conditional,
  revocable trust; multidimensional recursive abstraction (MRA); TAU and LAU;
  the innovation/evaluation double loop; dynamic sparse structure; continuity;
  and staged progression toward locally learning nodes.
- Trust concerns a node implementation in a specified context, with a specified
  verification criterion. Attention weights and repeated self-assertion are not
  validation evidence.
- Keep candidate generation separate from evidence-based authorization. A
  speculative abstraction may exist before it is trusted.
- Maintain a shared independent validator and comparable compute/information
  budgets across experimental groups. Held-out answers must not guide learning.
- Log negative results, total costs, assumptions, seeds, configuration, and code
  revision. Do not present illustrative curves as measurements.
- Preserve existing decomposition and evidence references when compressing a
  node. Do not silently overwrite trusted implementations.
- CART refers to controlled copies and capability ablation tests. It is not a
  policy requiring the running agent to damage itself.

## Implementation and testing

The initial core is standard-library Python. Add dependencies only for a
concrete implementation need. Follow `IMPLEMENTATION_CONTRACT.md` while that
document remains current. Use meaningful correctness and experiment-validity
tests; avoid tests that merely repeat the implementation. Run the relevant test
suite and bounded experiment before claiming a behavior works.

Do not launch indefinite learning jobs, paid resources, or scheduled experiments
merely because the research aims at continuous growth. Use explicit finite
budgets and the task's existing authorization.

## Close a work session

Update `CURRENT_STATE.md` with what actually ran, output paths, limitations, and
one concrete next step. Record substantive decisions in `docs/decisions/`,
update `CHANGELOG.md` for software changes, and move unresolved ideas to
`docs/research/OPEN_QUESTIONS.md`. Do not fabricate historical Git dates or
rewrite earlier ideas as though they were always the current theory.

The proposer has explicitly authorized public, open development of this TDSI
project. This does not authorize unrelated personal data publication. Preserve
third-party attribution and follow the actual repository license. Do not claim
a GitHub publication succeeded without verifying the destination and commit.
