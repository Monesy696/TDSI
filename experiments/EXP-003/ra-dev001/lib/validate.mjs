// RA-0 candidate validation pipeline. Fixes ACG review §2.2/§2.5:
//  - the independent evaluator is MANDATORY and actually called (no ignored validate param)
//  - illegal bindings fail explicitly; a behavior table never contains partial null rows
//  - dependency closure + expansion limits checked before semantic validation
// Every stage returns {stage, ok:false, code} on failure — never a silent null.
import { bindParams, checkDAG, expand, IdentityError } from './identity.mjs';
import { evalExpr, pairsOf } from './relsem.mjs';

export async function validateCandidate(cand, ctx) {
  // ctx: {universe, library, evaluator (EvaluatorClient), targetId, ledger, paramSpec, args}
  const fail = (stage, code, detail) => ({ ok: false, stage, code, detail: String(detail || '') });
  // 1. binding legality
  let bindings;
  try { bindings = bindParams(ctx.paramSpec || cand.paramSpec || [], ctx.args || {}, ctx.universe); }
  catch (e) { return fail('binding', e.code || 'ILLEGAL_BINDING', e.message); }
  ctx.ledger.charge('bind_check', Math.max(1, (ctx.paramSpec || cand.paramSpec || []).length));
  // 2. dependency DAG over library + candidate
  try { checkDAG([...ctx.library, cand]); }
  catch (e) { return fail('dag', e.code, e.message); }
  // 3. expansion to primitives with hard budget
  let expanded;
  try { expanded = expand(cand, [...ctx.library, cand], { maxNodes: ctx.maxNodes || 10000 }); }
  catch (e) { return fail('expand', e.code, e.message); }
  ctx.ledger.charge('expand_node', expanded.nodes);
  // 4. public-interpreter behavior table (learner side) — all rows must be legal pairs
  let table;
  try { table = pairsOf(evalExpr(expanded.tree, ctx.universe, ctx.ledger)); }
  catch (e) { return fail('public-eval', e.code || 'EVAL_ERROR', e.message); }
  for (const [a, b] of table) {
    if (!ctx.universe.objects.has(a) || !ctx.universe.objects.has(b))
      return fail('public-eval', 'ILLEGAL_PAIR', `${a}|${b}`);
  }
  // 5. INDEPENDENT evaluator — mandatory, actually invoked, billed
  if (!ctx.evaluator) return fail('independent', 'NO_EVALUATOR', 'independent evaluator required');
  const v = await ctx.evaluator.validate(expanded.tree, ctx.targetId);
  if (!v.ok) return fail('independent', v.error, v.detail);
  return { ok: true, equal: v.equal, bindings: bindings.bindings, tableRows: table.length, expandNodes: expanded.nodes };
}