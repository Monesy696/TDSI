# TDSI · Trust-Driven Self-Growing Intelligence

[简体中文](README.md) · [Research timeline](versions/README.md) · [Reproduction](docs/REPRODUCE.md) · [Pilot data](core/results/pilot/summary.csv)

![TDSI research landscape: the complete vision with explicit evidence boundaries.](docs/assets/hero.svg)

The repository provides a [complete theory panorama](THEORY.md), [core ideas](theory/CORE_IDEAS.md), a [source-linked history of ideas](IDEA_HISTORY.md), and an [offline interactive atlas](docs/index.html). Download the repository and open `docs/index.html` to search concepts, trace relationships, inspect evidence status, and zoom the panorama. The GitHub file viewer displays its source; no separately deployed website is claimed.

The full framework preserves multidimensional recursive abstraction, downward compression and upward expansion, recombination and re-abstraction, latent connections, node trust, TAU/LAU, CART, cognitive continuity, recursive problem-space expansion, and distributed self-growth. The current symbolic implementation covers a limited subset.

TDSI is an open research project led by [Monesy696](https://github.com/Monesy696). It asks whether **revocable permission to depend on verified capabilities** helps an agent acquire more independently validated capabilities under the same compute budget.

![The proposed TDSI dependency loop: propose, verify, authorize, reuse, and revalidate when assumptions change.](docs/assets/dependency-loop.svg)

For a simple example, let `I(x) = x + 1` and `D(x) = 2x`. Both operations are reliable, but `D(I(3)) = 8` and `I(D(3)) = 7`. A useful composite needs evidence for its own contract and order of operations. If a dependency changes, the system can recheck or revoke the composite. Verified composites can serve as units in later search.

## Current evidence

TDSI-Core v0.1.1 is a **centralized symbolic prototype**. It searches for compositions, stores them as versioned nodes, checks evidence and dependencies, and records revocations. Broader multidimensional abstraction, frozen-model integration, autonomous goals, and distributed growth remain research directions.

EXP-001 covered **20 paired seeds, four arms, and 3,200 learning tasks**. Dependency-aware trust (D) solved 647 of 800 tasks, versus 642 for contextual reliability (C), at a lower recorded proxy work count. Both averaged 6 of 12 on the final fixed-budget probes. All arms failed the two extra held-out high-order templates. The pilot leaves the main growth hypothesis open. [Report](core/results/pilot/REPORT.md) · [Raw tasks](core/results/pilot/tasks.csv) · [Paired differences](core/results/pilot/paired_D_C.csv)

## Run locally

Python 3.10+ standard library. No weights, GPU, or installation required.

```sh
git clone https://github.com/Monesy696/TDSI.git
cd TDSI/core
python -B -m unittest discover -s tests -v
python -B -m tdsi.experiment --seeds 2 --budget 1800 --probe-budget 650 --out results/smoke
```

See the [research guide](docs/RESEARCH_GUIDE.md) for the conceptual model, the [research state](RESEARCH_STATE.md) for the next controlled study, and [contributing](CONTRIBUTING.md) for proposing experiments or alternative hypotheses.

Code is **Apache 2.0**. Original research documents are **CC BY 4.0**. [License scope](LICENSE.md) · [Citation](CITATION.cff)

## Continue the same research across clients

Read [CURRENT_STATE.md](CURRENT_STATE.md), [THEORY.md](THEORY.md), [IDEA_HISTORY.md](IDEA_HISTORY.md), [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md), and the linked experiment reports. Run `python tools/research_sync.py start` before work and `python tools/research_sync.py check` before committing. Commit and push or merge the updated checkpoint; sharing a ChatGPT project alone does not establish file or code synchronization. The script checks Git revisions and freshness, not private client chat history. [Synchronization scope and limitations](docs/RESEARCH_SYNC.md)
