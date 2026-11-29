# TDSI research continuity

1. Begin by reading `CURRENT_STATE.md`, `THEORY.md`, `IDEA_HISTORY.md`, `OPEN_QUESTIONS.md`, and the reports named in the current state. Check the actual Git branch and commit before research.
2. Preserve the user's original ideas and source records: multidimensional recursive abstraction, downward compression and upward expansion, recombination and re-abstraction, latent connections, node trust, TAU, LAU, CART, recursive problem-space expansion, and distributed self-growth.
3. Distinguish original ideas, theoretical hypotheses, mathematical candidates or derivations, engineering implementation, and actual experimental evidence. Never promote a hypothesis to a demonstrated result.
4. The canonical current research entry point is `CURRENT_STATE.md`. `RESEARCH_STATE.md` is a compatibility entry point; `core/RESEARCH_STATE.md` is a historical engineering snapshot. Historical source files and original experiment outputs must remain intact.
5. At the end of a discussion or experiment, update the checkpoint, idea history, decisions, and open questions as appropriate. Record source revisions and experiment inputs. Commit changes to Git; a chat reply alone does not synchronize research.
6. Use `python tools/research_sync.py start` at the beginning and `python tools/research_sync.py check` before committing. A failed fetch or an offline run cannot establish freshness. Reconcile concurrent changes before continuing. Never force-push to resolve a research conflict.
7. Keep the project public, open-source, reproducible, and falsifiable. Publish negative and null results with the same visibility as positive results. Preserve original thought and Git history.
8. If changing visual content, update `docs/research-map.json` or the relevant template, then run `python tools/build_research_atlas.py`. Do not edit generated images or the generated HTML independently.

9. Read `TASKS.md`, `experiments/SUBMISSIONS.md` and `archive/STANDARD.md` for the task/result/archive workflow. Add original-source supplements instead of fabricating missing replies; maintain the transcript index, idea cards and research log when appropriate. A laboratory PR is a submitted result, not a merged or confirmed result. New `docs/assets/hub-*.svg` files are standalone editable SVG sources; synchronize the language variants and status descriptions. Existing generated atlas assets keep their existing source/generator workflow.

10. The visual-first homepage uses independent bilingual SVG sources in `docs/assets/visual-v4/`; read its README before editing. Keep both variants, alt text, research basis, evidence state and the canonical task/result ledger aligned. Do not modify the older generated atlas independently or treat a static concept diagram as measured evidence.
