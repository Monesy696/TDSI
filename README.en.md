<p align="center"><img src="docs/assets/hero.svg" alt="TDSI — Trust-Driven Self-Growing Intelligence" width="100%"></p>
<p align="center"><b>Trust · Multidimensional Recursive Abstraction · Self-Growth</b></p>
<p align="center"><a href="README.md">简体中文</a> · <a href="THEORY.md">Theory</a> · <a href="IDEA_HISTORY.md">Idea history</a> · <a href="experiments/RESULTS.md">Evidence</a> · <a href="OPEN_QUESTIONS.md">Open questions</a></p>

# TDSI: How can intelligence grow itself?

A practiced action no longer requires conscious planning of every muscle contraction. Existing capabilities can support higher-level thought and new behavior. **Can an artificial agent turn verified capabilities into reusable abstractions, recursively recombine them, and expand its problem space within finite resources?**

TDSI is an open research project initiated by [Monesy696](https://github.com/Monesy696). It studies trust as **revocable, context-bound permission to depend on a capability**, not as an assertion of permanent truth. It builds on existing computation, learning and verification methods rather than requiring their replacement.

> Research status: a theoretical hypothesis, a centralized symbolic prototype and reproducible pilots. Open-ended problem-space expansion and distributed self-growth remain unverified.

## 01 / Start here

| Path | Explore |
| :--- | :--- |
| Understand the idea | [Core ideas](theory/CORE_IDEAS.md) · [Full theory](THEORY.md) |
| Trace its origin | [Idea history](IDEA_HISTORY.md) · [Original sources](sources/README.md) |
| Study the mechanism | [Concepts](theory/CONCEPTS.md) · [Mathematics](theory/MATHEMATICS.md) · [Architecture](architecture/README.md) |
| Test or contribute | [Reproduction](docs/REPRODUCE.md) · [Open questions](OPEN_QUESTIONS.md) |
| Continue research | [Current checkpoint](CURRENT_STATE.md) · [EXP-002](experiments/EXP-002/PROTOCOL-DRAFT.md) |

The detailed research archive is primarily in Chinese; this page provides an English entry point.

## 02 / How the proposed mechanism works

- **Node trust.** Capabilities are the objects of trust; nodes are the minimum units of authorization. Evidence, context, risks and dependencies determine whether a version can be used. A relationship between trusted nodes requires its own validation. Attention proposes relevance; it is not proof.
- **MRA — Multidimensional Recursive Abstraction.** Downward compression turns complex processes into usable units. Upward expansion recombines and re-abstracts across functional, temporal, spatial, relational and causal dimensions, potentially creating new representations and problems. Abstraction may reduce planning cost without reducing primitive execution cost.
- **TAU / LAU.** Trusted Abstraction Units carry validated, revocable permissions; Latent Abstraction Units preserve unfinished structures, counterexamples and conditions for later reactivation. Their future value is uncertain.
- **Dual loops and reality grounding.** Innovation proposes candidates and goals; evaluation independently checks outcomes, rejects invalid claims and revokes authorization when necessary. Human-auditable external evaluation cannot be changed merely to declare progress.
- **Cognitive continuity and long-term plasticity.** Preserve incomplete thought and restartable state. CART is a controlled ablation and regeneration test in isolated copies, not a requirement for routine self-destruction. The longer-term proposal is a dynamic sparse network of locally learning nodes, with independently validated branching and fusion.

```mermaid
flowchart TD
    A["Capabilities + latent connections"] --> B["Innovation: associate, imagine, propose"]
    B --> C["Evaluation: practice, verify, challenge"]
    C -->|"Within validated scope"| D["TAU: revocable authorization"]
    C -->|"Insufficient or invalid evidence"| E["LAU: preserve with reactivation conditions"]
    D --> F["MRA: compress, recombine, re-abstract"]
    F --> G["Candidate capabilities, representations and problems"]
    G --> B
    E -->|"New knowledge or evidence"| B
    R["Counterexamples, drift, dependency changes"] --> C
    D --> A
```

*Conceptual relationships, not demonstrated causality. Candidate abstractions may precede validation; authorization requires evidence.*

[Full theory map](docs/assets/theory-panorama.svg) · [Theory](THEORY.md) · [Diagram sources](architecture/DIAGRAMS.md) · [Offline interactive atlas](docs/index.html) (download the repository and open the HTML file; GitHub shows its source).

## 03 / How the idea developed

| Stage | Research question |
| :--- | :--- |
| [Origin / 1.0](versions/README.md) | Can trust in practiced actions support exploration before detailed computation? |
| [2.0](versions/README.md) | Can latent connections, recombination and regeneration support growth? |
| [3.0](versions/README.md) | Can abstraction expand the problem space and preserve thought across interruptions? |
| [4.0](versions/4.0/README.md) | How can MRA, TAU/LAU, dual loops and grounding form a common checkpoint? |
| [4.1–4.3](IDEA_HISTORY.md) | What is the mathematical and engineering meaning of node-based trust? |
| [Post-4.3](versions/post-4.3/PROPOSAL.md) | How can centralized validation lead to locally learning, distributed nodes? |
| [Engineering](CURRENT_STATE.md) | Which mechanisms work under fair, reproducible tests? |

4.0 is the confirmed theory checkpoint; 4.1–4.3 are discussion labels. The post-4.3 proposal is awaiting review. Code versions are independent of theory versions. [Original records and source limitations](sources/README.md).

## 04 / What has actually been measured?

**Public EXP-001 pilot — [Core v0.1.1](core/README.md):** 20 paired seeds, four arms, 3,200 learning tasks.

| Arm | Solved / 800 | Final probe / 12 | Mean proxy work |
| :--- | ---: | ---: | ---: |
| A primitive search | 620 | 5.00 | 13,777.25 |
| B macros | 646 | 4.00 | 24,794.25 |
| C contextual reliability | 642 | 6.00 | 27,378.35 |
| D dependency trust | 647 | 6.00 | 26,823.95 |

D solved five more tasks than C at about 2% lower proxy work, but final probes tied. All arms failed two additional held-out high-order templates; A had the lowest cost and more drift-stage successes, and B had higher pre-drift growth efficiency. **The pilot does not establish sustained growth under equal cumulative budgets.** Template overlap, known drift and proxy costs limit the interpretation.

A separate desktop v0.1.0 delivery report describes 5,120 task rounds and a 9.31% increase in D's total work relative to C despite reduced calibration work. Its source/configuration mapping remains unresolved; the two records must not be pooled.

[Cross-version synthesis](experiments/EXP-001-SYNTHESIS.md) · [Public pilot report](core/results/pilot/REPORT.md) · [Raw tasks](core/results/pilot/tasks.csv) · [Counterexamples](experiments/COUNTEREXAMPLES.md)

**Next: [EXP-002](experiments/EXP-002/PROTOCOL-DRAFT.md).** Proposed, not yet run. Reconcile engineering versions, perform the stricter EXP-001-R1 (EXP-002-A), then independently test retrieval, structural deduplication and latent exploration. Use independent evaluation, strong controls and matched budgets.

## 05 / Reproduce and contribute

Python 3.10+ standard library. No GPU or model weights required.

```sh
git clone https://github.com/Monesy696/TDSI.git
cd TDSI/core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

[Full reproduction instructions](docs/REPRODUCE.md) · [P0 mathematical toy example](prototype/README.md)

Help by [reproducing results](https://github.com/Monesy696/TDSI/issues/new?template=reproduction.yml), [providing counterexamples](https://github.com/Monesy696/TDSI/issues/new?template=counterexample.yml), or [proposing experiments](https://github.com/Monesy696/TDSI/issues/new?template=research-proposal.yml). Null and negative results are welcome. [Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Research synchronization](docs/RESEARCH_SYNC.md)

---

<p align="center"><b>Open research · Reproducible · Falsifiable</b><br>Initiator: Monesy696 · Code Apache 2.0 · Original research documents CC BY 4.0<br><a href="LICENSE.md">License scope</a> · <a href="CITATION.cff">Citation</a> · <a href="README.md">简体中文</a></p>
