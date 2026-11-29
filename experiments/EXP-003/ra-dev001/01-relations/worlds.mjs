// RA-1 worlds: two carriers sharing a typed relational signature, different surface names.
// Carrier GRAPH: types X,H,Y; relations R:X→H, S:H→Y, D:X→Y.
// Carrier SCENE: types Cell,Mark,Target; relations adj:Cell→Mark, reach:Mark→Target, mark:Cell→Target.
// Hidden role correspondence (NOT given to learners): R↔adj, S↔reach, D↔mark.
// All randomness is seeded; worlds are small (8 objects) and enumerable.
import { Universe } from '../lib/relsem.mjs';

export const CARRIERS = {
  graph: { domain: 'graph', types: ['X', 'H', 'Y'], counts: [4, 2, 2], rels: [{ name: 'R', sig: ['X', 'H'] }, { name: 'S', sig: ['H', 'Y'] }, { name: 'D', sig: ['X', 'Y'] }] },
  scene: { domain: 'scene', types: ['Cell', 'Mark', 'Target'], counts: [4, 2, 2], rels: [{ name: 'adj', sig: ['Cell', 'Mark'] }, { name: 'reach', sig: ['Mark', 'Target'] }, { name: 'mark', sig: ['Cell', 'Target'] }] },
};
export const ROLE_NAMES = { graph: ['R', 'S', 'D'], scene: ['adj', 'reach', 'mark'] };
export const TRUE_ALIGNMENT = { R: 'adj', S: 'reach', D: 'mark' }; // diagnostic/oracle only

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function objectsFor(carrier, rng, prefix) {
  const c = CARRIERS[carrier]; const objs = [];
  c.types.forEach((t, ti) => { for (let i = 0; i < c.counts[ti]; i++) objs.push({ id: `${prefix}${t}${i}`, type: t }); });
  return objs;
}

// random relation pairs with target density; ensures each relation non-empty
function randomPairs(objs, sig, rng, density) {
  const src = objs.filter(o => o.type === sig[0]), dst = objs.filter(o => o.type === sig[1]);
  const all = [];
  for (const a of src) for (const b of dst) all.push([a.id, b.id]);
  // shuffle
  for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
  const k = Math.max(1, Math.round(all.length * density));
  return all.slice(0, k);
}

export function genWorld(carrier, seed, opts = {}) {
  const rng = mulberry32(seed);
  const prefix = opts.prefix || (carrier === 'graph' ? 'g' : 's');
  const objs = objectsFor(carrier, rng, prefix);
  const c = CARRIERS[carrier];
  const density = opts.density ?? (0.35 + rng() * 0.3);
  const rels = c.rels.map(r => ({ name: r.name, domain: c.domain, sig: r.sig, pairs: randomPairs(objs, r.sig, rng, opts.densities?.[r.name] ?? density) }));
  return { domain: c.domain, carrier, objects: objs, relations: rels, seed };
}

// C1: isomorphic recoding — same abstract pairs, renamed objects/relations across carriers
export function recodeWorld(graphWorld, seed) {
  const rng = mulberry32(seed ^ 0x9e37);
  const gObjs = graphWorld.objects;
  // permute object names within types, map to scene naming
  const byType = {};
  for (const o of gObjs) (byType[o.type] = byType[o.type] || []).push(o.id);
  const nameMap = new Map();
  const typeMap = { X: 'Cell', H: 'Mark', Y: 'Target' };
  for (const [t, ids] of Object.entries(byType)) {
    const perm = ids.slice();
    for (let i = perm.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
    perm.forEach((old, i) => nameMap.set(old, `s${typeMap[t]}${i}`));
  }
  const relMap = { R: 'adj', S: 'reach', D: 'mark' };
  const objs = gObjs.map(o => ({ id: nameMap.get(o.id), type: typeMap[o.type] }));
  const rels = graphWorld.relations.map(r => ({ name: relMap[r.name], domain: 'scene', sig: [typeMap[r.sig[0]], typeMap[r.sig[1]]], pairs: r.pairs.map(([a, b]) => [nameMap.get(a), nameMap.get(b)]) }));
  return { domain: 'scene', carrier: 'scene', objects: objs, relations: rels, seed, recodeOf: graphWorld.seed };
}

// ---- task families: role-based expressions (carrier-independent), role i = R/S/D or adj/reach/mark ----
// expr builders take the carrier's relation names
export const FAMILIES = {
  T1: n => ({ op: 'compose', l: { op: 'base', rel: n[0] }, r: { op: 'base', rel: n[1] } }),
  T2: n => ({ op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[0] } }, r: { op: 'base', rel: n[2] } }),
  T3: n => ({ op: 'inter', l: FAMILIES.T1(n), r: { op: 'base', rel: n[2] } }),
  T4: n => ({ op: 'union', l: FAMILIES.T1(n), r: { op: 'base', rel: n[2] } }),
  T5: n => ({ op: 'filter', c: FAMILIES.T1(n), side: 'src', type: null }), // type filled per carrier
  T6: n => ({ op: 'compose', l: { op: 'base', rel: n[2] }, r: { op: 'inverse', c: { op: 'base', rel: n[2] } } }),
  T7: n => ({ op: 'inverse', c: FAMILIES.T1(n) }),
  T8: n => ({ op: 'compose', l: { op: 'base', rel: n[0] }, r: { op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[0] } }, r: { op: 'base', rel: n[2] } } }),
  T9: n => ({ op: 'union', l: { op: 'inverse', c: FAMILIES.T1(n) }, r: { op: 'base', rel: n[2] } }),
  T10: n => ({ op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[1] } }, r: { op: 'inverse', c: { op: 'base', rel: n[0] } } }),
  T11: n => ({ op: 'compose', l: { op: 'filter', c: FAMILIES.T1(n), side: 'src', type: null }, r: { op: 'inverse', c: { op: 'base', rel: n[2] } } }),
  T12: n => ({ op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[1] } }, r: { op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[0] } }, r: { op: 'base', rel: n[2] } } }),
  T13: n => ({ op: 'filter', c: FAMILIES.T4(n), side: 'dst', type: null }),
  T14: n => ({ op: 'filter', c: FAMILIES.T6(n), side: 'src', type: null }),
  T15: n => ({ op: 'inter', l: FAMILIES.T6(n), r: { op: 'id', type: null } }),
  T16: n => ({ op: 'union', l: { op: 'inverse', c: { op: 'base', rel: n[2] } }, r: { op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[1] } }, r: { op: 'inverse', c: { op: 'base', rel: n[0] } } } }),
  T17: n => ({ op: 'filter', c: { op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[1] } }, r: { op: 'inverse', c: { op: 'base', rel: n[0] } } }, side: 'src', type: null }),
  T18: n => ({ op: 'compose', l: { op: 'inverse', c: { op: 'base', rel: n[2] } }, r: { op: 'base', rel: n[0] } }),
};
export function familyExpr(fam, carrier) {
  const e = FAMILIES[fam](ROLE_NAMES[carrier]);
  const T = CARRIERS[carrier].types;
  if (fam === 'T5' || fam === 'T14') e.type = T[0];
  if (fam === 'T11') e.l.type = T[0];       // nested filter inside compose
  if (fam === 'T13') e.type = T[2];
  if (fam === 'T17') e.type = T[2];
  if (fam === 'T15') e.r.type = T[0];       // nested id inside inter
  return e;
}
export const SOURCE_FAMS = ['T1', 'T2', 'T3', 'T5', 'T6'];
export const C2_FAMS = ['T4', 'T7', 'T8', 'T11', 'T12', 'T13'];
export const C4_FAMS = ['T10', 'T16', 'T17', 'T18'];

// examples: k positive pairs from target + k negative pairs outside target.
// mode 'conflict' (C3/indist): sample ONLY pairs where target and a rival expression agree,
// so public observations cannot distinguish them (rival = T1 when target = T3).
export function makeExamples(world, targetPairs, rng, k = 6, mode = 'normal', rivalPairs = null) {
  const all = [];
  for (const a of world.objects) for (const b of world.objects) all.push([a.id, b.id]);
  const tset = new Set(targetPairs.map(([a, b]) => a + '|' + b));
  let posPool = targetPairs.slice();
  let negPool = all.filter(([a, b]) => !tset.has(a + '|' + b));
  if (mode === 'conflict' && rivalPairs) {
    const rset = new Set(rivalPairs.map(([a, b]) => a + '|' + b));
    // positives: in both; negatives: in neither → observations identical for target & rival
    posPool = targetPairs.filter(([a, b]) => rset.has(a + '|' + b));
    negPool = all.filter(([a, b]) => !tset.has(a + '|' + b) && !rset.has(a + '|' + b));
  }
  const shuffle = arr => { for (let i = arr.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [arr[i], arr[j]] = [arr[j], arr[i]]; } return arr; };
  const pos = shuffle(posPool).slice(0, k);
  const neg = shuffle(negPool).slice(0, k);
  return { pos, neg, conflict: mode === 'conflict' && pos.length > 0 };
}

// approximate canonical key (1-round WL refinement over typed directed edges) for family grouping.
// Approximate by construction; flagged as such in reports (task book §2.2).
export function canonicalKey(world) {
  const ids = world.objects.map(o => o.id).sort();
  const type = new Map(world.objects.map(o => [o.id, o.type]));
  let color = new Map(ids.map(id => [id, type.get(id)]));
  for (let round = 0; round < 2; round++) {
    const sig = new Map();
    for (const id of ids) {
      const parts = [color.get(id)];
      for (const r of world.relations) {
        const out = r.pairs.filter(([a]) => a === id).map(([, b]) => color.get(b)).sort();
        const inc = r.pairs.filter(([, b]) => b === id).map(([a]) => color.get(a)).sort();
        parts.push(r.name + ':' + out.join(',') + '|' + inc.join(','));
      }
      sig.set(id, parts.join('#'));
    }
    const uniq = [...new Set([...sig.values()])].sort();
    const cmap = new Map(uniq.map((s, i) => [s, 'c' + i]));
    color = new Map(ids.map(id => [id, cmap.get(sig.get(id))]));
  }
  // relation-level multiset of colored pairs (relation names abstracted to role index by signature)
  const relSig = world.relations.map(r => r.sig.join('>')).sort();
  const colored = world.relations.map(r => r.pairs.map(([a, b]) => color.get(a) + '>' + color.get(b)).sort().join(',')).sort();
  return JSON.stringify([relSig, colored]);
}

export function toUniverse(world) { return new Universe(world.domain, world.objects, world.relations); }