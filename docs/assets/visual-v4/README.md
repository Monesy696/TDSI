# TDSI Visual Field Guide · v4

[Chinese home](../../../README.md) · [English home](../../../README.en.md) · [Theory](../../../THEORY.md) · [Design brief](../../design/RESEARCH-HUB-V4.md)

12 paired, standalone, editable SVG source diagrams (24 files), not generated outputs of the earlier atlas. The existing generated theory panorama and interactive atlas are retained unchanged. The homepage embeds these diagrams in the reading sequence, with alternative text and plain-text explanations. Click the images to inspect the source image at larger size. The diagrams express research concepts, not measured causal relations, except the explicitly labeled evidence chart.

| Theme | 中文图源 | English source | Research basis |
| --- | --- | --- | --- |
| Research vision | [ZH](hero.zh.svg) | [EN](hero.en.svg) | [Theory](../../../THEORY.md) |
| Origin | [ZH](origin.zh.svg) | [EN](origin.en.svg) | [Original discussion](../../../sources/transcripts/origin-recovered.md#origin-01) |
| Node trust | [ZH](node-trust.zh.svg) | [EN](node-trust.en.svg) | [Concepts](../../../theory/CONCEPTS.md) |
| MRA | [ZH](mra.zh.svg) | [EN](mra.en.svg) | [Core ideas](../../../theory/CORE_IDEAS.md) |
| TAU / LAU | [ZH](tau-lau.zh.svg) | [EN](tau-lau.en.svg) | [Concepts](../../../theory/CONCEPTS.md) |
| Dual loops | [ZH](dual-loop.zh.svg) | [EN](dual-loop.en.svg) | [Architecture](../../../architecture/README.md) |
| Problem space | [ZH](problem-space.zh.svg) | [EN](problem-space.en.svg) | [Open questions](../../../theory/OPEN-QUESTIONS.md) |
| Continuity | [ZH](continuity.zh.svg) | [EN](continuity.en.svg) | [Core ideas](../../../theory/CORE_IDEAS.md) |
| CART | [ZH](cart.zh.svg) | [EN](cart.en.svg) | [4.0 source](../../../versions/4.0/README.md) |
| Distributed growth | [ZH](distributed.zh.svg) | [EN](distributed.en.svg) | [Post-4.3 proposal](../../../versions/post-4.3/PROPOSAL.md) |
| Evolution | [ZH](evolution.zh.svg) | [EN](evolution.en.svg) | [Idea history](../../../IDEA_HISTORY.md) |
| Evidence | [ZH](evidence.zh.svg) | [EN](evidence.en.svg) | [Submissions ledger](../../../experiments/SUBMISSIONS.md) |

## Maintenance

- Common 900-unit wide dark canvas; mint = trust/stable interfaces, lavender = exploration and abstraction, blue = evidence, amber = uncertainty or review. Labels and descriptions also encode meaning.
- No scripts, external images, remote fonts or third-party assets. Browser-installed font fallback is used; layout at small widths and different installed fonts can vary.
- Edit both language SVGs together and keep the corresponding Markdown text and alt descriptions aligned. Review the source title/description, node labels, arrow directions, contrast and evidence status before publishing. Do not edit the existing generated atlas SVGs independently.
- Evidence SVG values are a fixed snapshot of the EXP-001 public pilot and EXP-002-A report at laboratory commit `be49bc751fd44549c8314c11b42324b1e08ad`; do not merge the separate desktop report with public pilot results. Update from original reports and review state before replacing the chart, preserving historical versions in Git.
- [Current state](../../../CURRENT_STATE.md) and [Tasks](../../../TASKS.md) govern live project status; these static illustrations are not a live monitoring system.

## Validation scope

This v4 uses source-level structural checks and approximate text-width estimates for 24 SVGs. The Chinese MRA SVG was also locally rasterized at 900 px and 360 px and inspected, with a stray compression-bracket arrow corrected in both language variants. The final Chinese source was matched to Git blob `0603ff01d056226ffeec546029255f8896d0591e`. Dense labels become smaller on narrow screens: use the adjacent readable text or open the full-size SVG. No claim of complete GitHub browser, theme, accessibility or mobile rendering validation.
