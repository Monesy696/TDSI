// RA-2 Phase A: functional value of abstraction via library-retention policies.
// COMMON frozen candidate pool (hash-identical across policies); real prediction period
// on visible past; per-task future opportunities; cost & coverage separated; full cost.
// Addresses ACG-DEV-003-REVIEW §2.4: no per-arm pools, no bits-only score, delayed-return control.
import { evalExpr, pairsOf } from '../lib/relsem.mjs';
import { behaviorKey } from '../01-relations/search.mjs';
import { containsSubtree } from '../01-relations/learn.mjs';

export function nodeCount(e) {
  if (!e || typeof e !== 'object') return 0;
  let n = 1;
  if (e.c) n += nodeCount(e.c);
  if (e.l) n += nodeCount(e.l);
  if (e.r) n += nodeCount(e.r);
  return n;
}
export function subExprs(e, acc = []) {
  if (!e || typeof e !== 'object') return acc;
  acc.push(e);
  if (e.c) subExprs(e.c, acc);
  if (e.l) subExprs(e.l, acc);
  if (e.r) subExprs(e.r, acc);
  return acc;
}
const ALPHABET = 13; // 7 ops + 3 rels + 3 types (public grammar size)
export function bitsOf(e) { return nodeCount(e) * Math.log2(ALPHABET); }

// Build a COMMON candidate pool from source task solutions (sub-expressions, dedup by behavior).
// solutions: [{expr, cost}] from flat search on source world. Each candidate carries a traceable
// behavior contract, formation cost (amortized source discovery), support frequency, deps, bits.
export function buildPool(solutions, universe) {
  const byKey = new Map();
  let totalCost = solutions.reduce((s, x) => s + x.cost, 0);
  for (const sol of solutions) {
    const subs = subExprs(sol.expr);
    const newKeys = [];
    for (const e of subs) {
      let pairs; try { pairs = pairsOf(evalExpr(e, universe)); } catch { continue; }
      const key = behaviorKey(pairs);
      if (!byKey.has(key)) {
        byKey.set(key, { id: 'c' + byKey.size, expr: e, key, pairs, size: nodeCount(e), bits: bitsOf(e), support: 0, formationCost: 0, deps: [] });
        newKeys.push(key);
      }
      byKey.get(key).support += 1; // counts appearances across source solutions (with multiplicity)
    }
    // amortize this solution's discovery cost over the NEW candidates it introduced
    const share = newKeys.length ? sol.cost / newKeys.length : 0;
    for (const k of newKeys) byKey.get(k).formationCost += share;
  }
  const pool = [...byKey.values()];
  // dependency closure: candidate deps = other pool candidates that are proper subtrees
  for (const c of pool) c.deps = pool.filter(o => o.id !== c.id && containsSubtree(c.expr, o.expr)).map(o => o.id);
  return { pool, totalSourceCost: totalCost };
}

// ---- retention policies: each selects top-K ids from the SAME pool ----
export function policyRandom(pool, K, rng) {
  const idx = pool.map((_, i) => i);
  for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
  return idx.slice(0, K).map(i => pool[i].id);
}
export function policyFrequency(pool, K) {
  return [...pool].sort((a, b) => b.support - a.support || a.size - b.size).slice(0, K).map(c => c.id);
}
// standard global MDL: greedy minimize dictionary bits + residual encoding of source solutions
export function policyMDL(pool, K, solutions) {
  const sel = [];
  const remaining = [...pool];
  function totalBits(selected) {
    const dict = selected.reduce((s, c) => s + c.bits, 0);
    let residual = 0;
    for (const sol of solutions) {
      // encode solution: each maximal subtree matching a selected candidate -> reference (log2(|sel|+1))
      const refBits = Math.log2(selected.length + 1);
      let covered = 0;
      const subs = subExprs(sol.expr);
      // greedy cover by largest selected candidates
      const used = new Set();
      for (const c of [...selected].sort((a, b) => b.size - a.size)) {
        for (let i = 0; i < subs.length; i++) {
          if (used.has(i)) continue;
          if (behaviorKey(pairsOf(evalExpr(subs[i], sol.universe))) === c.key) { used.add(i); covered += nodeCount(subs[i]); }
        }
      }
      const rawNodes = nodeCount(sol.expr);
      residual += (rawNodes - covered) * Math.log2(ALPHABET) + (used.size) * refBits;
    }
    return dict + residual;
  }
  let cur = totalBits(sel);
  while (sel.length < K && remaining.length) {
    let best = null, bestBits = cur;
    for (const c of remaining) {
      const b = totalBits([...sel, c]);
      if (b < bestBits) { bestBits = b; best = c; }
    }
    if (!best) break;
    sel.push(best); remaining.splice(remaining.indexOf(best), 1); cur = bestBits;
  }
  // equal-capacity fill: if MDL optimum < K, fill remaining slots with smallest-bits candidates
  // (pre-registered capacity match; documented as forcing MDL to its non-optimal capacity).
  while (sel.length < K && remaining.length) {
    remaining.sort((a, b) => a.bits - b.bits);
    sel.push(remaining.shift());
  }
  return sel.map(c => c.id);
}
// search-value prediction: per-candidate independent search-saving estimate on VISIBLE dev replay.
// savings_c = sum_h w_h * (flatCost_h - seededCost_h(c)); net = savings - formation - maintain.
// NOTE: independent-value approximation (task book warns against summing correlated marginals);
// real causal value is adjudicated by the paired policy replay on frozen future tasks, not this score.
export function policySearchValue(pool, K, devMeasurements, w, maintainCost) {
  const scored = pool.map(c => {
    const m = devMeasurements[c.id] || { savings: 0 };
    const net = m.savings - c.formationCost - maintainCost;
    return { id: c.id, net };
  });
  return scored.sort((a, b) => b.net - a.net).slice(0, K).map(x => x.id);
}