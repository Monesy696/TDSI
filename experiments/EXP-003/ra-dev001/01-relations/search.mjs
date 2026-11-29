// RA-1 shared solver: bottom-up relational expression enumeration with semantic dedup,
// example-consistency pruning, and mandatory independent validation of consistent candidates.
// IDENTICAL for all groups; groups differ only in pre-search nominations.
import { evalExpr, pairsOf } from '../lib/relsem.mjs';
import { BudgetInterrupt } from '../lib/resources.mjs';

export function behaviorKey(pairs) { return pairs.map(([a, b]) => a + '|' + b).sort().join(';'); }

export function consistent(pairs, examples) {
  const set = new Set(pairs.map(([a, b]) => a + '|' + b));
  for (const [a, b] of examples.pos) if (!set.has(a + '|' + b)) return false;
  for (const [a, b] of examples.neg) if (set.has(a + '|' + b)) return false;
  return true;
}

// validate-and-accept loop shared by nominations and flat search.
// ctx: {universe, examples, evaluator, targetId, ledger, tried:Set, maxValidations}
export async function tryCandidate(expr, ctx, source) {
  let pairs;
  try { pairs = pairsOf(evalExpr(expr, ctx.universe, ctx.ledger)); }
  catch (e) { return { accepted: false, reason: 'eval-error', code: e.code }; }
  ctx.ledger.charge('rel_filter_test', ctx.examples.pos.length + ctx.examples.neg.length);
  if (!consistent(pairs, ctx.examples)) return { accepted: false, reason: 'inconsistent' };
  const key = behaviorKey(pairs);
  if (ctx.tried.has(key)) return { accepted: false, reason: 'already-validated' };
  ctx.tried.add(key);
  const v = await ctx.evaluator.validate(expr, ctx.targetId);
  ctx.validations = (ctx.validations || 0) + 1;
  if (!v.ok) return { accepted: false, reason: 'evaluator-error', code: v.error };
  if (v.equal) return { accepted: true, source, expr, pairs };
  return { accepted: false, reason: 'rejected-full-domain', key };
}

// flat enumeration; returns first accepted candidate or budget/size exhaustion.
export async function flatSearch(ctx, opts = {}) {
  const maxSize = opts.maxSize ?? 6;
  const u = ctx.universe;
  const types = [...new Set([...u.objects.values()])];
  const relNames = [...u.relations.keys()];
  const levels = new Map(); // size -> Map(behaviorKey -> {expr,pairs})
  const seen = new Set();
  let evaluated = 0;
  // extraSeeds: library-derived building blocks tried FIRST at size 1 (same enumerator,
  // different experience reuse). Each seed carries a provenance tag for attribution.
  const seedKeys = new Map();

  async function consider(expr, size) {
    let pairs;
    try { pairs = pairsOf(evalExpr(expr, u, ctx.ledger)); }
    catch (e) { return null; } // illegal/over-limit expressions pruned
    evaluated++;
    const key = behaviorKey(pairs);
    if (seen.has(key)) return null;
    seen.add(key);
    if (!levels.has(size)) levels.set(size, new Map());
    levels.get(size).set(key, { expr, pairs });
    if (size === 1 && opts._seedPending) { seedKeys.set(key, opts._seedPending); opts._seedPending = null; }
    // consistency + validation
    ctx.ledger.charge('rel_filter_test', ctx.examples.pos.length + ctx.examples.neg.length);
    if (consistent(pairs, ctx.examples) && !ctx.tried.has(key)) {
      ctx.tried.add(key);
      const v = await ctx.evaluator.validate(expr, ctx.targetId);
      ctx.validations = (ctx.validations || 0) + 1;
      if (v.ok && v.equal) return { accepted: true, source: seedKeys.has(key) ? 'library' : 'search', seedKind: seedKeys.get(key) || null, expr, pairs };
    }
    return null;
  }

  // seeds first (priority = the pre-registered mechanism difference)
  for (const sd of opts.extraSeeds || []) {
    opts._seedPending = sd.kind;
    const hit = await consider(sd.expr, 1);
    opts._seedPending = null;
    if (hit) { hit.seedKind = sd.kind; return { ...hit, evaluated }; }
  }
  // size 1
  for (const r of relNames) {
    const hit = await consider({ op: 'base', rel: r }, 1); if (hit) return { ...hit, evaluated };
  }
  for (const t of types) {
    const hit = await consider({ op: 'id', type: t }, 1); if (hit) return { ...hit, evaluated };
  }
  // sizes 2..maxSize
  for (let size = 2; size <= maxSize; size++) {
    const prev = levels.get(size - 1);
    if (prev) {
      for (const { expr } of prev.values()) {
        let hit = await consider({ op: 'inverse', c: expr }, size); if (hit) return { ...hit, evaluated };
        for (const side of ['src', 'dst']) for (const t of types) {
          hit = await consider({ op: 'filter', c: expr, side, type: t }, size); if (hit) return { ...hit, evaluated };
        }
      }
    }
    for (let a = 1; a <= size - 2; a++) {
      const b = size - 1 - a;
      const LA = levels.get(a), LB = levels.get(b);
      if (!LA || !LB) continue;
      for (const { expr: le } of LA.values()) for (const { expr: re } of LB.values()) {
        for (const op of ['compose', 'union', 'inter']) {
          const hit = await consider({ op, l: le, r: re }, size); if (hit) return { ...hit, evaluated };
        }
      }
    }
  }
  return { accepted: false, reason: 'exhausted', evaluated };
}