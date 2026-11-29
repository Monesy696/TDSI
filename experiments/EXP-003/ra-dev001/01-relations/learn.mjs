// RA-1 learners: R (relational schema transfer), E (exact skills), A (subtree library proxy).
// R templates: relation-role variables extracted from solved source expressions.
// Alignment: inferred from public type-role correspondence + signature matching (charged).
// A is a SAME-AUTHOR simplified proxy for program-library learning (DreamCoder-style reuse),
// NOT a reproduction of an external implementation; recorded per task book §6.
import { ROLE_NAMES, CARRIERS, TRUE_ALIGNMENT } from './worlds.mjs';
import { idKey, primId } from '../lib/identity.mjs';
import { sha256, snapshot } from '../lib/freeze.mjs';

// ---- template extraction ----
function exprToTemplate(expr, srcNames) {
  function rec(e) {
    if (e.op === 'base') return { op: 'var', role: srcNames.indexOf(e.rel) };
    if (e.op === 'id') return { ...e };
    if (e.op === 'inverse' || e.op === 'filter') return { ...e, c: rec(e.c) };
    if (e.op === 'compose' || e.op === 'union' || e.op === 'inter') return { ...e, l: rec(e.l), r: rec(e.r) };
    return e;
  }
  return rec(expr);
}
function templateKey(t) { return JSON.stringify(t); }
function instantiate(t, names) {
  function rec(e) {
    if (e.op === 'var') return { op: 'base', rel: names[e.role] };
    if (e.op === 'id') return { ...e };
    if (e.op === 'inverse' || e.op === 'filter') return { ...e, c: rec(e.c) };
    if (e.op === 'compose' || e.op === 'union' || e.op === 'inter') return { ...e, l: rec(e.l), r: rec(e.r) };
    return e;
  }
  return rec(t);
}
function exprSize(e) {
  if (e.op === 'base' || e.op === 'id' || e.op === 'var') return 1;
  if (e.op === 'inverse' || e.op === 'filter') return 1 + exprSize(e.c);
  return 1 + exprSize(e.l) + exprSize(e.r);
}

// ---- alignment inference (public type correspondence is part of the shared decode interface) ----
export const PUBLIC_TYPE_MAP = { X: 'Cell', H: 'Mark', Y: 'Target' }; // given representation, documented
export function inferAlignment(targetWorld, ledger) {
  // match source roles to target relation names by mapped signature
  const map = {};
  const src = CARRIERS.graph.rels;
  for (const r of src) {
    const want = r.sig.map(t => PUBLIC_TYPE_MAP[t]).join('>');
    const hit = targetWorld.relations.find(tr => tr.sig.join('>') === want);
    if (!hit) return null;
    map[r.name] = hit.name;
    ledger.charge('bind_check', 2);
  }
  ledger.charge('index_insert', Object.keys(map).length);
  return map;
}
export function shamAlignment(map) { // pre-registered wrong correspondence: rotate roles by 1
  const names = ROLE_NAMES.graph.map(n => map[n]);
  const rotated = [names[1], names[2], names[0]];
  const out = {}; ROLE_NAMES.graph.forEach((n, i) => out[n] = rotated[i]);
  return out;
}

// ---- learner state ----
export function makeLearner(kind, capacity = 16) {
  return { kind, capacity, templates: new Map(), skills: [], subtrees: new Map(), solved: [], alignment: null };
}

export function learnFromSolved(learner, expr, carrier, ledger) {
  const names = ROLE_NAMES[carrier];
  learner.solved.push({ expr, carrier });
  if (learner.kind === 'R' || learner.kind === 'R-local' || learner.kind === 'R-sham' || learner.kind === 'R-oracle') {
    const t = exprToTemplate(expr, names);
    const k = carrier + '|' + templateKey(t); // carrier-keyed: source/target templates never merge
    const cur = learner.templates.get(k) || { template: t, support: 0, size: exprSize(expr), carrier };
    cur.support++;
    learner.templates.set(k, cur);
    ledger.charge('candidate_form');
    // capacity: keep highest support, then smallest
    if (learner.templates.size > learner.capacity) {
      const worst = [...learner.templates.entries()].sort((a, b) => a[1].support - b[1].support || b[1].size - a[1].size)[0];
      learner.templates.delete(worst[0]);
    }
  }
  if (learner.kind === 'E') {
    learner.skills.push({ expr, carrier });
    ledger.charge('store_entry');
    if (learner.skills.length > learner.capacity) learner.skills.shift();
  }
  if (learner.kind === 'A') {
    // mine subtrees size>=2
    const subs = [];
    (function rec(e) {
      if (exprSize(e) >= 2) subs.push(e);
      if (e.op === 'inverse' || e.op === 'filter') rec(e.c);
      if (e.op === 'compose' || e.op === 'union' || e.op === 'inter') { rec(e.l); rec(e.r); }
    })(expr);
    for (const s of subs) {
      const k = JSON.stringify(s);
      const cur = learner.subtrees.get(k) || { expr: s, freq: 0, size: exprSize(s), carrier };
      cur.freq++; learner.subtrees.set(k, cur);
    }
    ledger.charge('candidate_form');
    if (learner.subtrees.size > learner.capacity) {
      const worst = [...learner.subtrees.entries()].sort((a, b) => a[1].freq - b[1].freq || b[1].size - a[1].size)[0];
      learner.subtrees.delete(worst[0]);
    }
  }
}

// ---- nominations (ordered, capped) ----
export function nominate(learner, targetWorld, ledger, cap = 8) {
  const out = [];
  const tnames = ROLE_NAMES[targetWorld.carrier];
  if (learner.kind === 'R' || learner.kind === 'R-sham' || learner.kind === 'R-oracle') {
    const map = learner.alignment;
    const ts = [...learner.templates.values()].sort((a, b) => b.support - a.support || a.size - b.size);
    for (const t of ts) {
      if (out.length >= cap) break;
      if (t.carrier === 'graph') { if (!map) continue; out.push(instantiate(t.template, ROLE_NAMES.graph.map(n => map[n]))); }
      else out.push(instantiate(t.template, tnames));
      ledger.charge('index_lookup');
    }
  } else if (learner.kind === 'R-local') {
    // TARGET-learned templates only; source templates retained in snapshot for audit, never nominated
    const ts = [...learner.templates.values()].filter(t => t.carrier === targetWorld.carrier).sort((a, b) => b.support - a.support || a.size - b.size);
    for (const t of ts) { if (out.length >= cap) break; out.push(instantiate(t.template, tnames)); ledger.charge('index_lookup'); }
  } else if (learner.kind === 'E') {
    for (const sk of learner.skills.slice().reverse()) { if (sk.carrier !== targetWorld.carrier) continue; if (out.length >= cap) break; out.push(sk.expr); ledger.charge('index_lookup'); }
  } else if (learner.kind === 'A') {
    const lib = [...learner.subtrees.values()].filter(s => s.freq >= 2 && s.carrier === targetWorld.carrier).sort((a, b) => b.freq - a.freq || a.size - b.size);
    for (const s of lib) { if (out.length >= cap) break; out.push(s.expr); ledger.charge('index_lookup'); }
    // recombine: binary ops over top library pairs, inverse of top entries
    for (let i = 0; i < lib.length && out.length < cap; i++) {
      out.push({ op: 'inverse', c: lib[i].expr }); ledger.charge('index_lookup');
      for (let j = 0; j < lib.length && out.length < cap; j++) {
        out.push({ op: 'compose', l: lib[i].expr, r: lib[j].expr }); ledger.charge('index_lookup');
      }
    }
  }
  return out.slice(0, cap);
}

// freeze source snapshot for audit (content hash)
export function freezeSource(learner) {
  // deep-COPY before freezing: the live learner must remain mutable after snapshotting
  return snapshot('source-' + learner.kind, structuredClone({
    templates: [...learner.templates.values()],
    skills: learner.skills,
    subtrees: [...learner.subtrees.values()],
    solvedCount: learner.solved.length,
  }));
}
// seeds = library-derived building blocks for the shared seeded search (replaces flat nomination).
// kind tags enable transfer attribution: source-template vs target-template vs exact-skill vs subtree.
export function restoreSource(learner, snap) {
  // fresh per-condition learner restored from the frozen source snapshot (deep copy)
  const p = structuredClone(snap.payload);
  for (const t of p.templates) learner.templates.set(t.carrier + '|' + templateKey(t.template), t);
  for (const sk of p.skills) learner.skills.push(sk);
  for (const s of p.subtrees) learner.subtrees.set(JSON.stringify(s.expr), s);
}

export function learnerSeeds(learner, targetWorld, ledger, cap = 16) {
  const out = [];
  const tnames = ROLE_NAMES[targetWorld.carrier];
  const push = (expr, kind) => { if (out.length < cap) { out.push({ expr, kind }); ledger.charge('index_lookup'); } };
  if (learner.kind === 'R' || learner.kind === 'R-sham' || learner.kind === 'R-oracle') {
    const ts = [...learner.templates.values()].sort((a, b) => b.support - a.support || a.size - b.size);
    for (const t of ts) {
      if (t.carrier === 'graph') { if (learner.alignment) push(instantiate(t.template, ROLE_NAMES.graph.map(n => learner.alignment[n])), 'source-template'); }
      else push(instantiate(t.template, tnames), 'target-template');
    }
  } else if (learner.kind === 'R-local') {
    const ts = [...learner.templates.values()].filter(t => t.carrier === targetWorld.carrier).sort((a, b) => b.support - a.support || a.size - b.size);
    for (const t of ts) push(instantiate(t.template, tnames), 'target-template');
  } else if (learner.kind === 'E') {
    for (const sk of learner.skills.slice().reverse()) if (sk.carrier === targetWorld.carrier) push(sk.expr, 'exact-skill');
  } else if (learner.kind === 'A') {
    const lib = [...learner.subtrees.values()].filter(s => s.freq >= 2 && s.carrier === targetWorld.carrier).sort((a, b) => b.freq - a.freq || a.size - b.size);
    for (const s of lib) push(s.expr, 'subtree');
  }
  return out;
}
// structural subtree containment for attribution of composed solutions
export function containsSubtree(expr, seed) {
  const target = JSON.stringify(seed);
  let found = false;
  (function rec(e) {
    if (found) return;
    if (JSON.stringify(e) === target) { found = true; return; }
    if (e.op === 'inverse' || e.op === 'filter') rec(e.c);
    if (e.op === 'compose' || e.op === 'union' || e.op === 'inter') { rec(e.l); rec(e.r); }
  })(expr);
  return found;
}
