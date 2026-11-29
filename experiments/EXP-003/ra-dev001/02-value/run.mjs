// RA-2 Phase A driver (multi-seed). Run: node run.mjs <config.json> <outDir>
// COMMON frozen candidate pool across ALL policies WITHIN each independent world block (hash-identical).
// Real prediction period on visible dev replay; frozen NEW future evaluation. Same graph carrier
// throughout (isolates retention-value mechanism; NOT stacked with RA-1 transfer). Independent evaluator.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { execFileSync } from 'node:child_process';
import { genWorld, familyExpr, makeExamples, mulberry32, canonicalKey, toUniverse, SOURCE_FAMS } from '../01-relations/worlds.mjs';
import { flatSearch, behaviorKey } from '../01-relations/search.mjs';
import { pairsOf, evalExpr } from '../lib/relsem.mjs';
import { EvaluatorClient } from '../lib/evaluator.mjs';
import { Ledger, BudgetInterrupt } from '../lib/resources.mjs';
import { sha256 } from '../lib/freeze.mjs';
import { buildPool, policyRandom, policyFrequency, policyMDL, policySearchValue } from './value.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const outDir = process.argv[3] || join(here, 'runs', 'ra2-dev');
mkdirSync(outDir, { recursive: true }); mkdirSync(join(outDir, 'hosts'), { recursive: true });
const logPath = join(outDir, 'evaluator-log.jsonl');
const rows = []; const failures = [];
const t0 = Date.now(); const cpu0 = process.cpuUsage();

function hostConfig(world, tasks, tag) {
  const targets = {};
  tasks.forEach((t, i) => { targets[`${tag}t${i}`] = { worldId: world.domain + tag, pairs: t.targetPairs }; });
  return { logPath, worlds: { [world.domain + tag]: { domain: world.domain, objects: world.objects, relations: world.relations } }, targets };
}
function mkTask(world, fam, rng) {
  const expr = familyExpr(fam, world.carrier);
  const u = toUniverse(world);
  const targetPairs = pairsOf(evalExpr(expr, u));
  return { fam, world, expr, targetPairs, examples: makeExamples(world, targetPairs, rng, cfg.examplesK), worldKey: canonicalKey(world), universe: u };
}
async function solve(task, targetId, ev, budget, seeds, maxSize) {
  const ledger = new Ledger('ra2', budget);
  const prev = ev.ledger; ev.ledger = ledger;
  const ctx = { universe: task.universe, examples: task.examples, evaluator: ev, targetId, ledger, tried: new Set(), validations: 0 };
  const out = { status: 'budget', units: 0, validations: 0, seedKind: null, acceptedSource: null };
  try {
    const acc = await flatSearch(ctx, { maxSize, extraSeeds: seeds });
    out.units = ledger.spent; out.validations = ctx.validations;
    if (acc && acc.accepted) { out.status = 'pass'; out.acceptedSource = acc.source; out.seedKind = acc.seedKind || null; }
    else out.status = acc?.reason === 'exhausted' ? 'exhausted' : 'budget';
  } catch (e) {
    if (e instanceof BudgetInterrupt) { out.status = 'budget'; out.units = ledger.spent; out.validations = ctx.validations; }
    else { out.status = 'error'; out.error = String(e.message).slice(0, 200); failures.push({ fam: task.fam, error: out.error }); }
  }
  ev.ledger = prev; out.physical = ledger.physical();
  return out;
}
function poolHashOf(pool) { return sha256(pool.map(c => ({ id: c.id, expr: c.expr, key: c.key, size: c.size, bits: c.bits, support: c.support, formationCost: c.formationCost, deps: c.deps }))); }

async function runSeed(seed) {
  const srcWorld = genWorld('graph', seed * 10 + 0);
  const devWorld = genWorld('graph', seed * 10 + 1);
  const futWorld = genWorld('graph', seed * 10 + 2);
  const srcRng = mulberry32(seed ^ 0x77), devRng = mulberry32((seed + 1) ^ 0x77), futRng = mulberry32((seed + 2) ^ 0x77);
  // 1. source -> common pool
  const srcTasks = (cfg.srcFams || SOURCE_FAMS).map(f => mkTask(srcWorld, f, srcRng));
  const srcPath = join(outDir, 'hosts', `host-src-${seed}.json`);
  writeFileSync(srcPath, JSON.stringify(hostConfig(srcWorld, srcTasks, 'src')));
  const srcLedger = new Ledger('src', cfg.Bsource);
  const srcEv = new EvaluatorClient(srcPath, srcLedger, `src-${seed}`); await srcEv.publicInfo();
  const solutions = [];
  for (let i = 0; i < srcTasks.length; i++) {
    const r = await solve(srcTasks[i], `srct${i}`, srcEv, cfg.bSource, [], cfg.maxSize);
    if (r.status === 'pass') solutions.push({ expr: srcTasks[i].expr, cost: r.units, universe: srcTasks[i].universe });
    rows.push({ phase: 'source', seed, fam: srcTasks[i].fam, ...r });
  }
  srcEv.close();
  const { pool, totalSourceCost } = buildPool(solutions, toUniverse(srcWorld));
  const poolHash = poolHashOf(pool);
  // 2. dev replay prediction
  const devTasks = cfg.devFams.map(f => mkTask(devWorld, f, devRng));
  const devPath = join(outDir, 'hosts', `host-dev-${seed}.json`);
  writeFileSync(devPath, JSON.stringify(hostConfig(devWorld, devTasks, 'dev')));
  const devEv = new EvaluatorClient(devPath, new Ledger('dev', cfg.Bdev), `dev-${seed}`); await devEv.publicInfo();
  const devFlat = [];
  for (let i = 0; i < devTasks.length; i++) devFlat.push(await solve(devTasks[i], `devt${i}`, devEv, cfg.bDev, [], cfg.maxSize));
  const devMeasurements = {};
  for (const c of pool) {
    let savings = 0;
    for (let i = 0; i < devTasks.length; i++) {
      const seeded = await solve(devTasks[i], `devt${i}`, devEv, cfg.bDev, [{ expr: c.expr, kind: 'pool' }], cfg.maxSize);
      if (devFlat[i].status === 'pass' && seeded.status === 'pass') savings += cfg.discount * Math.max(0, devFlat[i].units - seeded.units);
      rows.push({ phase: 'dev-predict', seed, cand: c.id, fam: devTasks[i].fam, flatUnits: devFlat[i].units, flatStatus: devFlat[i].status, seededUnits: seeded.units, seededStatus: seeded.status });
    }
    devMeasurements[c.id] = { savings };
  }
  devEv.close();
  // 3. policy selection (common pool)
  const K = cfg.capacity;
  const selections = {
    random: policyRandom(pool, K, mulberry32(cfg.policySeed + seed)),
    frequency: policyFrequency(pool, K),
    mdl: policyMDL(pool, K, solutions),
    searchValue: policySearchValue(pool, K, devMeasurements, cfg.discount, cfg.maintainCost),
    all: pool.map(c => c.id),
    none: [],
  };
  // 4. frozen future evaluation
  const futTasks = [...cfg.futureEarly, ...cfg.futureLate].map((f, i) => ({ ...mkTask(futWorld, f, futRng), half: i < cfg.futureEarly.length ? 'early' : 'late' }));
  const futPath = join(outDir, 'hosts', `host-fut-${seed}.json`);
  writeFileSync(futPath, JSON.stringify(hostConfig(futWorld, futTasks, 'fut')));
  const futEv = new EvaluatorClient(futPath, new Ledger('fut', cfg.Bfut), `fut-${seed}`); await futEv.publicInfo();
  const byId = Object.fromEntries(pool.map(c => [c.id, c]));
  const seedAgg = {};
  function bump(key, r) { seedAgg[key] = seedAgg[key] || { n: 0, pass: 0, wrong: 0, budget: 0, exhausted: 0, units: 0, validations: 0 }; const a = seedAgg[key]; a.n++; a[r.status] = (a[r.status] || 0) + 1; a.units += r.units; a.validations += r.validations; }
  for (const [pol, ids] of Object.entries(selections)) {
    const seeds = ids.map(id => ({ expr: byId[id].expr, kind: 'pool' }));
    for (let i = 0; i < futTasks.length; i++) {
      const t = futTasks[i]; const r = await solve(t, `futt${i}`, futEv, cfg.bTarget, seeds, cfg.maxSize);
      rows.push({ phase: 'future', seed, policy: pol, fam: t.fam, half: t.half, ...r });
      bump(`${pol}|${t.half}`, r); bump(`${pol}|all`, r);
    }
  }
  // 5. single-candidate causal replay
  function findCandByFam(fam) { const key = behaviorKey(pairsOf(evalExpr(familyExpr(fam, 'graph'), toUniverse(srcWorld)))); const c = pool.find(x => x.key === key); return c ? c.id : pool[0].id; }
  const aId = findCandByFam(cfg.singleCandidate), aDelayId = findCandByFam(cfg.delayedCandidate);
  const matchedId = pool.find(c => c.id !== aId && c.size === byId[aId].size)?.id || pool.find(c => c.id !== aId).id;
  const variants = {
    'with-a': [{ expr: byId[aId].expr, kind: 'pool' }], 'without-a': [], 'expanded-a': [],
    'matched-cap': [{ expr: byId[matchedId].expr, kind: 'pool' }],
    'with-delay': [{ expr: byId[aDelayId].expr, kind: 'pool' }], 'without-delay': [],
  };
  for (const [v, seeds] of Object.entries(variants)) {
    for (let i = 0; i < futTasks.length; i++) {
      const t = futTasks[i]; const r = await solve(t, `futt${i}`, futEv, cfg.bTarget, seeds, cfg.maxSize);
      rows.push({ phase: 'single', seed, variant: v, fam: t.fam, half: t.half, ...r });
      bump(`${v}|${t.half}`, r); bump(`${v}|all`, r);
    }
  }
  futEv.close();
  return { seed, poolHash, poolSize: pool.length, totalSourceCost, selections, devMeasurements, agg: seedAgg, aId, aDelayId, matchedId };
}

// ---- main multi-seed loop ----
const perSeed = [];
for (const seed of cfg.seeds) { perSeed.push(await runSeed(seed)); console.log(`seed ${seed} done (${((Date.now() - t0) / 1000).toFixed(0)}s)`); }

// aggregate across seeds
const agg = {};
for (const ps of perSeed) for (const [k, a] of Object.entries(ps.agg)) {
  agg[k] = agg[k] || { n: 0, pass: 0, wrong: 0, budget: 0, exhausted: 0, units: 0, validations: 0, seeds: [] };
  const g = agg[k]; g.n += a.n; g.pass += a.pass; g.wrong += a.wrong; g.budget += a.budget; g.exhausted += a.exhausted; g.units += a.units; g.validations += a.validations;
  g.seeds.push({ seed: ps.seed, pass: a.pass, n: a.n, units: a.units });
}
// paired contrasts by seed (coverage pass/n)
function paired(polA, polB, half) {
  const diffs = perSeed.map(ps => { const A = ps.agg[`${polA}|${half}`], B = ps.agg[`${polB}|${half}`]; return (A.pass / A.n) - (B.pass / B.n); });
  const n = diffs.length, mean = diffs.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(diffs.reduce((a, d) => a + (d - mean) ** 2, 0) / Math.max(1, n - 1));
  const tcrit = n === 12 ? 2.201 : 2.0; const h = tcrit * sd / Math.sqrt(n);
  const costA = perSeed.reduce((s, ps) => s + ps.agg[`${polA}|${half}`].units, 0) / perSeed.reduce((s, ps) => s + ps.agg[`${polA}|${half}`].n, 0);
  const costB = perSeed.reduce((s, ps) => s + ps.agg[`${polB}|${half}`].units, 0) / perSeed.reduce((s, ps) => s + ps.agg[`${polB}|${half}`].n, 0);
  return { polA, polB, half, n, meanDiff: mean, ci95: [mean - h, mean + h], sd, costA, costB, costRatio: costB ? costA / costB : null, diffs };
}
const contrasts = [];
for (const pol of ['random', 'frequency', 'searchValue', 'all', 'none']) contrasts.push(paired(pol, 'mdl', 'all'));
contrasts.push(paired('searchValue', 'frequency', 'all'));
contrasts.push(paired('searchValue', 'frequency', 'late'));
contrasts.push(paired('searchValue', 'frequency', 'early'));
contrasts.push(paired('searchValue', 'random', 'all'));
// single-candidate paired (with-a vs without-a etc.)
function pairedSingle(vA, vB, half) {
  const diffs = perSeed.map(ps => (ps.agg[`${vA}|${half}`].pass / ps.agg[`${vA}|${half}`].n) - (ps.agg[`${vB}|${half}`].pass / ps.agg[`${vB}|${half}`].n));
  const n = diffs.length, mean = diffs.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(diffs.reduce((a, d) => a + (d - mean) ** 2, 0) / Math.max(1, n - 1));
  const h = (n === 12 ? 2.201 : 2.0) * sd / Math.sqrt(n);
  const costA = perSeed.reduce((s, ps) => s + ps.agg[`${vA}|${half}`].units, 0) / perSeed.reduce((s, ps) => s + ps.agg[`${vA}|${half}`].n, 0);
  const costB = perSeed.reduce((s, ps) => s + ps.agg[`${vB}|${half}`].units, 0) / perSeed.reduce((s, ps) => s + ps.agg[`${vB}|${half}`].n, 0);
  return { vA, vB, half, n, meanDiff: mean, ci95: [mean - h, mean + h], costA, costB, costRatio: costB ? costA / costB : null };
}
const singleContrasts = [pairedSingle('with-a', 'without-a', 'all'), pairedSingle('with-a', 'expanded-a', 'all'), pairedSingle('with-a', 'matched-cap', 'all'), pairedSingle('with-delay', 'without-delay', 'late')];

const cpu = process.cpuUsage(cpu0);
const summary = { config: cfg, K: cfg.capacity, perSeed: perSeed.map(p => ({ seed: p.seed, poolHash: p.poolHash, poolSize: p.poolSize, totalSourceCost: p.totalSourceCost, selections: p.selections, aId: p.aId, aDelayId: p.aDelayId })), agg, contrasts, singleContrasts, failures,
  physical: { wallMs: Date.now() - t0, userCpuMs: cpu.user / 1000, sysCpuMs: cpu.system / 1000, peakRssKB: process.resourceUsage().maxRSS } };
writeFileSync(join(outDir, 'ra2-raw.json.gz'), gzipSync(JSON.stringify(rows)));
writeFileSync(join(outDir, 'ra2-summary.json'), JSON.stringify(summary, null, 1));
writeFileSync(join(outDir, 'failures.json'), JSON.stringify(failures, null, 1));
const hashes = {};
for (const f of ['value.mjs', 'run.mjs', '../01-relations/worlds.mjs', '../01-relations/search.mjs', '../01-relations/learn.mjs', '../lib/relsem.mjs', '../lib/relsem-alt.mjs', '../lib/evaluator.mjs', '../lib/evaluator-host.mjs', '../lib/resources.mjs', '../lib/freeze.mjs']) { try { hashes[f] = sha256(readFileSync(join(here, f))); } catch { } }
let source = 'none'; try { source = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(); } catch { }
writeFileSync(join(outDir, 'manifest.json'), JSON.stringify({ source, node: process.version, config: cfg, hashes }, null, 1));
console.log(JSON.stringify({ contrasts: contrasts.filter(c => c.half === 'all'), singleContrasts, physical: summary.physical }, null, 1));