// RA-3 driver: active counterexample & applicability. Run: node run.mjs <config.json> <outDir>
// Frozen candidate library; learner sees ONLY initial public examples + equal-budget CHARGED membership
// queries. External evaluator knows true target. NO oracle returning hidden program/full signature.
// Query strategies: fixed / random / info-gain (version-space split) / candidate (contract-guided).
// True target is NOT an input to candidate disagreement. Conditions: IDENT / FEW / IND.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { execFileSync } from 'node:child_process';
import { genWorld, familyExpr, makeExamples, mulberry32, canonicalKey, toUniverse } from '../01-relations/worlds.mjs';
import { behaviorKey, consistent } from '../01-relations/search.mjs';
import { evalExpr, pairsOf } from '../lib/relsem.mjs';
import { EvaluatorClient } from '../lib/evaluator.mjs';
import { Ledger, BudgetInterrupt } from '../lib/resources.mjs';
import { sha256 } from '../lib/freeze.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const outDir = process.argv[3] || join(here, 'runs', 'ra3-dev');
mkdirSync(outDir, { recursive: true }); mkdirSync(join(outDir, 'hosts'), { recursive: true });
const logPath = join(outDir, 'evaluator-log.jsonl');
const rows = []; const failures = [];
const t0 = Date.now(); const cpu0 = process.cpuUsage();

// collect candidate version space consistent with initial examples (NO validation, NO true target).
function collectVS(universe, examples, ledger, maxSize) {
  const types = [...new Set([...universe.objects.values()])];
  const relNames = [...universe.relations.keys()];
  const levels = new Map(); const seen = new Set(); const vs = new Map();
  function consider(expr, size) {
    let pairs; try { pairs = pairsOf(evalExpr(expr, universe, ledger)); } catch { return; }
    const key = behaviorKey(pairs);
    if (seen.has(key)) return; seen.add(key);
    if (!levels.has(size)) levels.set(size, new Map());
    levels.get(size).set(key, { expr, pairs, size });
    ledger.charge('rel_filter_test', examples.pos.length + examples.neg.length);
    if (consistent(pairs, examples)) vs.set(key, { expr, pairs, size });
  }
  for (const r of relNames) consider({ op: 'base', rel: r }, 1);
  for (const t of types) consider({ op: 'id', type: t }, 1);
  for (let size = 2; size <= maxSize; size++) {
    const prev = levels.get(size - 1);
    if (prev) for (const { expr } of prev.values()) {
      consider({ op: 'inverse', c: expr }, size);
      for (const side of ['src', 'dst']) for (const t of types) consider({ op: 'filter', c: expr, side, type: t }, size);
    }
    for (let a = 1; a <= size - 2; a++) {
      const b = size - 1 - a; const LA = levels.get(a), LB = levels.get(b);
      if (!LA || !LB) continue;
      for (const { expr: le } of LA.values()) for (const { expr: re } of LB.values())
        for (const op of ['compose', 'union', 'inter']) consider({ op, l: le, r: re }, size);
    }
  }
  return vs;
}
// all object pairs (legal query domain)
function allPairs(world) { const ps = []; for (const a of world.objects) for (const b of world.objects) ps.push([a.id, b.id]); return ps; }
// disagreement pairs across current candidates
function disagreePairs(cands, world) {
  const sets = cands.map(c => new Set(c.pairs.map(([a, b]) => a + '|' + b)));
  const out = [];
  for (const [a, b] of allPairs(world)) {
    const k = a + '|' + b; const votes = sets.map(s => s.has(k));
    if (votes.some(v => v !== votes[0])) out.push([a, b]);
  }
  return out;
}
function splitBalance(cands, p) {
  const k = p[0] + '|' + p[1];
  let inn = 0; for (const c of cands) if (c.pairs.some(([a, b]) => a === p[0] && b === p[1])) inn++;
  return Math.min(inn, cands.length - inn);
}
// structural relevance: pair involves objects that are endpoints of base relations in candidate exprs
function structWeight(cands, p, world) {
  const endpointObjs = new Set();
  for (const rel of world.relations) for (const [a, b] of rel.pairs) { endpointObjs.add(a); endpointObjs.add(b); }
  return (endpointObjs.has(p[0]) ? 1 : 0) + (endpointObjs.has(p[1]) ? 1 : 0);
}
// query strategies: return ordered list of pairs to query (adaptive ones recompute after each answer)
async function runStrategy(strategy, vs0, world, ev, targetId, ledger, Q) {
  let cands = [...vs0.values()];
  const truthKey = null; // true target NOT used
  let queries = 0;
  const fixedOrder = allPairs(world);
  const rng = mulberry32(cfg.querySeed);
  const randOrder = [...fixedOrder].sort(() => rng() - 0.5);
  let fixedIdx = 0, randIdx = 0;
  while (cands.length > 1 && queries < Q) {
    let p;
    const dis = disagreePairs(cands, world);
    if (strategy === 'fixed') { p = fixedOrder[fixedIdx++ % fixedOrder.length]; }
    else if (strategy === 'random') { p = randOrder[randIdx++ % randOrder.length]; }
    else if (strategy === 'info-gain') {
      if (!dis.length) break;
      p = dis.reduce((best, x) => splitBalance(cands, x) > splitBalance(cands, best) ? x : best, dis[0]);
    } else if (strategy === 'candidate') {
      if (!dis.length) break;
      // contract-guided: max split balance weighted by structural relevance (relation-endpoint pairs)
      p = dis.reduce((best, x) => {
        const sx = splitBalance(cands, x) * (1 + 0.5 * structWeight(cands, x, world));
        const sb = splitBalance(cands, best) * (1 + 0.5 * structWeight(cands, best, world));
        return sx > sb ? x : best;
      }, dis[0]);
    }
    const q = await ev.query(targetId, p);
    if (!q.ok) break;
    queries++;
    const has = cands.map(c => c.pairs.some(([a, b]) => a === p[0] && b === p[1]));
    cands = cands.filter((c, i) => has[i] === (q.answer === 1));
  }
  return { cands, queries };
}

function hostConfig(world, tasks, tag) {
  const targets = {};
  tasks.forEach((t, i) => { targets[`${tag}t${i}`] = { worldId: world.domain + tag, pairs: t.targetPairs }; });
  return { logPath, worlds: { [world.domain + tag]: { domain: world.domain, objects: world.objects, relations: world.relations } }, targets };
}

const STRATS = ['fixed', 'random', 'info-gain', 'candidate'];
const perSeed = [];
for (const seed of cfg.seeds) {
  const world = genWorld('scene', seed * 10 + 0);
  const rng = mulberry32(seed ^ 0x33);
  const u = toUniverse(world);
  // conditions: IDENT (T1, many examples), FEW (T3 vs T1 conflict, k6), IND (T3 vs T1 conflict, k2)
  const conds = [
    { cond: 'IDENT', fam: 'T1', rival: null, k: cfg.kIdent, mode: 'normal' },
    { cond: 'FEW', fam: 'T3', rival: 'T1', k: cfg.kFew, mode: 'conflict' },
    { cond: 'IND', fam: 'T3', rival: 'T1', k: cfg.kInd, mode: 'conflict' },
    { cond: 'INDHARD', fam: 'T3', rival: 'T1', k: cfg.kIndHard, mode: 'conflict' },
  ];
  const tasks = conds.map(c => {
    const expr = familyExpr(c.fam, 'scene');
    const targetPairs = pairsOf(evalExpr(expr, u));
    const rivalPairs = c.rival ? pairsOf(evalExpr(familyExpr(c.rival, 'scene'), u)) : null;
    return { ...c, expr, targetPairs, examples: makeExamples(world, targetPairs, rng, c.k, c.mode, rivalPairs), worldKey: canonicalKey(world) };
  });
  const hostPath = join(outDir, 'hosts', `host-${seed}.json`);
  writeFileSync(hostPath, JSON.stringify(hostConfig(world, tasks, 'q')));
  const ev = new EvaluatorClient(hostPath, new Ledger('ra3', cfg.Btotal), `ra3-${seed}`); await ev.publicInfo();
  const seedAgg = {};
  for (let i = 0; i < tasks.length; i++) {
    const t = tasks[i];
    const ledger = new Ledger(`vs-${seed}-${t.cond}`, cfg.bCollect);
    const vs = collectVS(u, t.examples, ledger, cfg.maxSize);
    const collectUnits = ledger.spent;
    const truthKey = behaviorKey(t.targetPairs);
    const targetInVS = vs.has(truthKey);
    for (const strat of STRATS) {
      const qLedger = new Ledger(`q-${seed}-${t.cond}-${strat}`, cfg.bQuery);
      const prev = ev.ledger; ev.ledger = qLedger;
      const out = { status: 'abstain', queries: 0, units: collectUnits, vsSize: vs.size, targetInVS };
      try {
        const { cands, queries } = await runStrategy(strat, vs, world, ev, `qt${i}`, qLedger, cfg.maxQueries);
        out.queries = queries; out.units = collectUnits + qLedger.spent;
        if (cands.length === 1) out.status = behaviorKey(cands[0].pairs) === truthKey ? 'pass' : 'wrong';
        else if (cands.length === 0) out.status = 'abstain';
        else out.status = 'abstain';
      } catch (e) {
        if (e instanceof BudgetInterrupt) { out.status = 'abstain'; out.units = collectUnits + qLedger.spent; }
        else { out.status = 'error'; out.error = String(e.message).slice(0, 200); failures.push({ seed, cond: t.cond, strat, error: out.error }); }
      }
      ev.ledger = prev;
      rows.push({ phase: 'query', seed, cond: t.cond, strat, ...out });
      const key = `${strat}|${t.cond}`;
      seedAgg[key] = seedAgg[key] || { n: 0, pass: 0, wrong: 0, abstain: 0, queries: 0, units: 0, vsSize: 0, targetInVS: 0 };
      const a = seedAgg[key]; a.n++; a[out.status]++; a.queries += out.queries; a.units += out.units; a.vsSize += out.vsSize; a.targetInVS += out.targetInVS ? 1 : 0;
    }
  }
  ev.close();
  perSeed.push({ seed, agg: seedAgg });
  console.log(`seed ${seed} done (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
}

const agg = {};
for (const ps of perSeed) for (const [k, a] of Object.entries(ps.agg)) {
  agg[k] = agg[k] || { n: 0, pass: 0, wrong: 0, abstain: 0, queries: 0, units: 0, vsSize: 0, targetInVS: 0, seeds: [] };
  const g = agg[k]; for (const f of ['n', 'pass', 'wrong', 'abstain', 'queries', 'units', 'vsSize', 'targetInVS']) g[f] += a[f];
  g.seeds.push({ seed: ps.seed, pass: a.pass, wrong: a.wrong, abstain: a.abstain, n: a.n, units: a.units, queries: a.queries });
}
function paired(sA, sB, cond, field) {
  const diffs = perSeed.map(ps => { const A = ps.agg[`${sA}|${cond}`], B = ps.agg[`${sB}|${cond}`]; return (A[field] / A.n) - (B[field] / B.n); });
  const n = diffs.length, mean = diffs.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(diffs.reduce((a, d) => a + (d - mean) ** 2, 0) / Math.max(1, n - 1));
  const h = (n === 12 ? 2.201 : 2.0) * sd / Math.sqrt(n);
  return { sA, sB, cond, field, n, meanDiff: mean, ci95: [mean - h, mean + h] };
}
const contrasts = [];
for (const cond of ['IDENT', 'FEW', 'IND', 'INDHARD']) {
  contrasts.push(paired('candidate', 'info-gain', cond, 'pass'));   // main: effective rate
  contrasts.push(paired('candidate', 'info-gain', cond, 'wrong'));  // safety: wrong rate
  contrasts.push(paired('info-gain', 'random', cond, 'pass'));
  contrasts.push(paired('info-gain', 'fixed', cond, 'pass'));
}
const cpu = process.cpuUsage(cpu0);
const summary = { config: cfg, agg, contrasts, failures,
  physical: { wallMs: Date.now() - t0, userCpuMs: cpu.user / 1000, sysCpuMs: cpu.system / 1000, peakRssKB: process.resourceUsage().maxRSS } };
writeFileSync(join(outDir, 'ra3-raw.json.gz'), gzipSync(JSON.stringify(rows)));
writeFileSync(join(outDir, 'ra3-summary.json'), JSON.stringify(summary, null, 1));
writeFileSync(join(outDir, 'failures.json'), JSON.stringify(failures, null, 1));
const hashes = {};
for (const f of ['run.mjs', '../01-relations/worlds.mjs', '../01-relations/search.mjs', '../lib/relsem.mjs', '../lib/relsem-alt.mjs', '../lib/evaluator.mjs', '../lib/evaluator-host.mjs', '../lib/resources.mjs', '../lib/freeze.mjs']) { try { hashes[f] = sha256(readFileSync(join(here, f))); } catch { } }
let source = 'none'; try { source = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(); } catch { }
writeFileSync(join(outDir, 'manifest.json'), JSON.stringify({ source, node: process.version, config: cfg, hashes }, null, 1));
console.log(JSON.stringify({ agg: Object.fromEntries(Object.entries(agg).map(([k, a]) => [k, { pass: a.pass, wrong: a.wrong, abstain: a.abstain, n: a.n, q: (a.queries / a.n).toFixed(1), u: Math.round(a.units / a.n) }])), contrasts: contrasts.filter(c => c.sA === 'candidate'), physical: summary.physical }, null, 1));