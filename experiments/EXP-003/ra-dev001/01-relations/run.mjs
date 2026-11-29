// RA-1 experiment driver. Run: node run.mjs <config.json> <outDir>
// All arms share: worlds, task streams, examples, solver, validation policy, budgets.
// Differences are ONLY the pre-registered nomination mechanisms.
import { readFileSync, writeFileSync, mkdirSync, appendFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { execFileSync } from 'node:child_process';
import { genWorld, recodeWorld, familyExpr, makeExamples, mulberry32, canonicalKey, toUniverse, ROLE_NAMES, SOURCE_FAMS, C2_FAMS, C4_FAMS } from './worlds.mjs';
import { flatSearch, tryCandidate, behaviorKey, consistent } from './search.mjs';
import { makeLearner, learnFromSolved, learnerSeeds, containsSubtree, inferAlignment, shamAlignment, freezeSource, restoreSource } from './learn.mjs';
import { pairsOf, evalExpr } from '../lib/relsem.mjs';
import { EvaluatorClient } from '../lib/evaluator.mjs';
import { Ledger, BudgetInterrupt, RunResources } from '../lib/resources.mjs';
import { sha256 } from '../lib/freeze.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const outDir = process.argv[3] || join(here, 'runs', 'ra1-dev');
mkdirSync(outDir, { recursive: true });
const logPath = join(outDir, 'evaluator-log.jsonl');

const ARMS = cfg.arms; // ['F','E','A','R-shared','R-local','R-sham','R-oracle','F-e2e']
const rows = []; const failures = [];
const t0 = Date.now(); const cpu0 = process.cpuUsage();

function armKind(arm) { return arm === 'R-shared' ? 'R' : arm === 'F-e2e' ? 'F' : arm; }

// build per-seed world/task plan (shared by all arms)
function buildPlan(seed) {
  const srcWorld = genWorld('graph', seed * 10 + 0);
  const c1World = recodeWorld(srcWorld, seed);
  const c2World = genWorld('scene', seed * 10 + 2);
  const c3Worlds = [genWorld('scene', seed * 10 + 3), genWorld('scene', seed * 10 + 4)];
  const c4Worlds = [genWorld('scene', seed * 10 + 5), genWorld('scene', seed * 10 + 6)];
  const indWorlds = [genWorld('scene', seed * 10 + 7), genWorld('scene', seed * 10 + 8)];
  const rng = mulberry32(seed ^ 0x51ab);
  const tasks = [];
  const add = (cond, world, fam, mode = 'normal', rivalFam = null) => {
    const expr = familyExpr(fam, world.carrier);
    const u = toUniverse(world);
    const targetPairs = pairsOf(evalExpr(expr, u));
    const rivalPairs = rivalFam ? pairsOf(evalExpr(familyExpr(rivalFam, world.carrier), u)) : null;
    const examples = makeExamples(world, targetPairs, rng, cfg.examplesK, mode, rivalPairs);
    tasks.push({ cond, world, fam, expr, targetPairs, examples, mode, worldKey: canonicalKey(world) });
  };
  for (const f of SOURCE_FAMS) add('C1', c1World, f);
  for (const f of C2_FAMS) add('C2', c2World, f);
  for (const w of c3Worlds) { add('C3', w, 'T3', 'conflict', 'T1'); add('C3', w, 'T1', 'conflict', 'T3'); }
  for (const w of c4Worlds) { for (const f of C4_FAMS) add('C4', w, f); }
  for (const w of indWorlds) { add('IND', w, 'T3', 'conflict', 'T1'); add('IND', w, 'T1', 'conflict', 'T3'); }
  // source tasks
  const srcTasks = SOURCE_FAMS.map(f => {
    const expr = familyExpr(f, 'graph');
    const u = toUniverse(srcWorld);
    const targetPairs = pairsOf(evalExpr(expr, u));
    return { fam: f, world: srcWorld, expr, targetPairs, examples: makeExamples(srcWorld, targetPairs, rng, cfg.examplesK), worldKey: canonicalKey(srcWorld) };
  });
  return { srcWorld, srcTasks, tasks };
}

// evaluator host config per world: targets = all task expressions on that world
function hostConfigFor(world, tasks, tag) {
  const targets = {};
  tasks.forEach((t, i) => { targets[`${tag}t${i}`] = { worldId: world.domain + tag, pairs: t.targetPairs }; });
  return { logPath, worlds: { [world.domain + tag]: { domain: world.domain, objects: world.objects, relations: world.relations } }, targets };
}

async function solveTask(arm, learner, task, targetId, ev, budget, opts = {}) {
  const u = toUniverse(task.world);
  const ledger = new Ledger(`${arm}-task`, budget);
  const prevLedger = ev.ledger; ev.ledger = ledger; // validation/query costs charge THIS task's budget
  const ctx = { universe: u, examples: task.examples, evaluator: ev, targetId, ledger, tried: new Set(), validations: 0 };
  const row = { arm, cond: task.cond, fam: task.fam, mode: task.mode, worldKey: task.worldKey, status: 'budget', units: 0, validations: 0, nominations: 0, acceptedSource: null, queries: 0 };
  try {
    if (task.cond === 'IND' && !opts.oracle) {
      // indistinguishable condition: NO full-domain validation; membership queries only.
      // collect consistent behaviors, then query to disambiguate or abstain.
      const behaviors = new Map();
      const collectCtx = { ...ctx, evaluator: { validate: async () => ({ ok: true, equal: false }) } }; // validation disabled
      // enumerate collecting consistent behaviors (reuse flatSearch machinery via custom loop)
      const indSeeds = learnerSeeds(learner, task.world, ledger, cfg.nomCap);
      await collectBehaviors(collectCtx, behaviors, cfg.indMaxSize ?? cfg.maxSize, indSeeds);
      row.units = ledger.spent;
      const truthKey = behaviorKey(task.targetPairs);
      let cands = [...behaviors.entries()];
      const qBudget = cfg.indQueries;
      while (cands.length > 1 && row.queries < qBudget) {
        // find a pair where candidates disagree
        const dis = findDisagreement(cands.map(([, p]) => p), task.world);
        if (!dis) break;
        const q = await ev.query(targetId, dis);
        if (!q.ok) break;
        row.queries++;
        cands = cands.filter(([, pairs]) => {
          const has = pairs.some(([a, b]) => a === dis[0] && b === dis[1]);
          return has === (q.answer === 1);
        });
      }
      row.units = ledger.spent;
      if (cands.length === 1) {
        row.status = cands[0][0] === truthKey ? 'pass' : 'wrong';
        row.acceptedSource = 'ind-query';
      } else if (cands.length === 0) row.status = 'abstain';
      else row.status = 'abstain';
    } else {
      // library seeds first, then the SAME shared enumerator composes from them
      const seeds = learnerSeeds(learner, task.world, ledger, cfg.nomCap);
      row.nominations = seeds.length;
      const accepted = await flatSearch(ctx, { maxSize: cfg.maxSize, extraSeeds: seeds });
      row.units = ledger.spent; row.validations = ctx.validations;
      if (accepted && accepted.accepted) {
        row.status = 'pass';
        row.acceptedSource = accepted.source === 'library' ? 'library-direct'
          : seeds.some(sd => containsSubtree(accepted.expr, sd.expr)) ? 'library-composed' : 'search';
        row.seedKind = accepted.seedKind || (seeds.find(sd => containsSubtree(accepted.expr, sd.expr)) || {}).kind || null;
        learnFromSolved(learner, accepted.expr, task.world.carrier, ledger);
        row.units = ledger.spent;
      } else row.status = accepted?.reason === 'exhausted' ? 'exhausted' : 'budget';
    }
  } catch (e) {
    if (e instanceof BudgetInterrupt) { row.status = task.cond === 'IND' ? 'abstain' : 'budget'; row.units = ledger.spent; row.validations = ctx.validations; }
    else { row.status = 'error'; row.error = String(e.message).slice(0, 200); failures.push({ arm, fam: task.fam, error: row.error }); }
  }
  ev.ledger = prevLedger;
  row.physical = ledger.physical();
  return row;
}

// collect consistent behaviors without validation (IND)
async function collectBehaviors(ctx, behaviors, maxSize, seeds = []) {
  const u = ctx.universe;
  const types = [...new Set([...u.objects.values()])];
  const relNames = [...u.relations.keys()];
  const levels = new Map(); const seen = new Set();
  function consider(expr, size) {
    let pairs;
    try { pairs = pairsOf(evalExpr(expr, u, ctx.ledger)); } catch { return; }
    const key = behaviorKey(pairs);
    if (seen.has(key)) return;
    seen.add(key);
    if (!levels.has(size)) levels.set(size, new Map());
    levels.get(size).set(key, { expr, pairs });
    ctx.ledger.charge('rel_filter_test', ctx.examples.pos.length + ctx.examples.neg.length);
    if (consistent(pairs, ctx.examples)) behaviors.set(key, pairs);
  }
  for (const sd of seeds) consider(sd.expr, 1);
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
}
function findDisagreement(pairSets, world) {
  const sets = pairSets.map(p => new Set(p.map(([a, b]) => a + '|' + b)));
  for (const a of world.objects) for (const b of world.objects) {
    const k = a.id + '|' + b.id;
    const votes = sets.map(s => s.has(k));
    if (votes.some(v => v !== votes[0])) return [a.id, b.id];
  }
  return null;
}

// ---- main loop ----
const summaryAgg = {};
for (const seed of cfg.seeds) {
  const plan = buildPlan(seed);
  // group tasks by world for evaluator hosting
  const worldGroups = new Map();
  for (const t of plan.tasks) {
    const k = t.world.domain + '|' + t.world.seed + '|' + t.worldKey;
    if (!worldGroups.has(k)) worldGroups.set(k, { world: t.world, tasks: [] });
    worldGroups.get(k).tasks.push(t);
  }
  for (const arm of ARMS) {
    const kind = armKind(arm);
    const learner = makeLearner(kind, cfg.capacity);
    const learnLedger = new Ledger(`${arm}-learning`, cfg.Blearning);
    let sourceCost = 0;
    // source phase (F-e2e skips; its source budget is reallocated to target tasks)
    if (arm !== 'F-e2e') {
      mkdirSync(join(outDir,'hosts'),{recursive:true});
      const cfgPath = join(outDir, 'hosts', `host-src-${seed}-${arm}.json`);
      const hc = hostConfigFor(plan.srcWorld, plan.srcTasks, 'src');
      writeFileSync(cfgPath, JSON.stringify(hc));
      const ev = new EvaluatorClient(cfgPath, learnLedger, `${arm}-src`);
      await ev.publicInfo();
      for (let i = 0; i < plan.srcTasks.length; i++) {
        const t = plan.srcTasks[i];
        const r = await solveTask(arm, learner, { ...t, cond: 'SRC' }, `srct${i}`, ev, cfg.bSource);
        rows.push({ ...r, seed, arm });
      }
      ev.close();
      sourceCost = learnLedger.spent;
    }
    const snap = freezeSource(learner);
    const extraBudget = arm === 'F-e2e' ? Math.round(cfg.bSource * cfg.sourceTasks / plan.tasks.length) : 0; // full source budget opportunity reallocated
    // target phase: EACH CONDITION is an independent paired block — fresh learner restored
    // from the frozen source snapshot (R-shared) or empty target state (R-local/others).
    // No cross-condition accumulation: the on/off contrast stays clean.
    let gi = 0;
    for (const cond of ['C1', 'C2', 'C3', 'C4', 'IND']) {
      const condLearner = makeLearner(kind, cfg.capacity);
      if (arm !== 'F-e2e') restoreSource(condLearner, snap);
      if (kind === 'R' || kind === 'R-sham') {
        const firstTask = plan.tasks.find(t => t.cond === cond);
        condLearner.alignment = inferAlignment(firstTask.world, learnLedger);
        if (kind === 'R-sham' && condLearner.alignment) condLearner.alignment = shamAlignment(condLearner.alignment);
      }
      if (kind === 'R-oracle') condLearner.alignment = { R: 'adj', S: 'reach', D: 'mark' };
      const condGroups = [...worldGroups.values()].filter(g => g.tasks[0].cond === cond);
      for (const g of condGroups) {
        const cfgPath = join(outDir, 'hosts', `host-${seed}-${arm}-${cond}-w${gi}.json`);
        writeFileSync(cfgPath, JSON.stringify(hostConfigFor(g.world, g.tasks, `w${gi}`)));
        const ev = new EvaluatorClient(cfgPath, learnLedger, `${arm}-${cond}-w${gi}`);
        await ev.publicInfo();
        for (let i = 0; i < g.tasks.length; i++) {
          const t = g.tasks[i];
          const r = await solveTask(arm, condLearner, t, `w${gi}t${i}`, ev, (t.cond === 'IND' ? (cfg.indBudget ?? cfg.bTarget) : cfg.bTarget) + extraBudget);
          rows.push({ ...r, seed, arm, sourceCost });
        }
        ev.close(); gi++;
      }
    }
    // per seed×arm aggregation
    const armRows = rows.filter(r => r.seed === seed && r.arm === arm && r.cond !== 'SRC');
    for (const cond of ['C1', 'C2', 'C3', 'C4', 'IND']) {
      const cr = armRows.filter(r => r.cond === cond);
      const key = `${arm}|${cond}`;
      summaryAgg[key] = summaryAgg[key] || { n: 0, pass: 0, wrong: 0, abstain: 0, budget: 0, exhausted: 0, units: 0, validations: 0, queries: 0, seeds: [] };
      const a = summaryAgg[key];
      a.n += cr.length; a.pass += cr.filter(r => r.status === 'pass').length;
      a.wrong += cr.filter(r => r.status === 'wrong').length; a.abstain += cr.filter(r => r.status === 'abstain').length;
      a.budget += cr.filter(r => r.status === 'budget').length; a.exhausted += cr.filter(r => r.status === 'exhausted').length;
      a.units += cr.reduce((s, r) => s + r.units, 0); a.validations += cr.reduce((s, r) => s + r.validations, 0);
      a.queries += cr.reduce((s, r) => s + (r.queries || 0), 0);
      a.seeds.push({ seed, pass: cr.filter(r => r.status === 'pass').length, n: cr.length, units: cr.reduce((s, r) => s + r.units, 0) });
    }
  }
  console.log(`seed ${seed} done (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
}

// contrasts: paired by seed on coverage (pass/n per condition)
function pairedContrast(armA, armB, cond) {
  const A = summaryAgg[`${armA}|${cond}`], B = summaryAgg[`${armB}|${cond}`];
  if (!A || !B) return null;
  const diffs = A.seeds.map((s, i) => (s.pass / s.n) - (B.seeds[i].pass / B.seeds[i].n));
  const n = diffs.length, mean = diffs.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(diffs.reduce((a, d) => a + (d - mean) ** 2, 0) / (n - 1));
  const t975 = 2.201; // t(11) 97.5% for n=12; general fallback below
  const tcrit = n === 12 ? 2.201 : 2.0;
  const half = tcrit * sd / Math.sqrt(n);
  const costA = A.units / A.n, costB = B.units / B.n;
  return { armA, armB, cond, n, meanDiff: mean, ci95: [mean - half, mean + half], sd, costA, costB, costRatio: costB ? costA / costB : null, diffs };
}
const contrasts = [];
for (const cond of ['C1', 'C2', 'C3', 'C4', 'IND']) {
  contrasts.push(pairedContrast('R-shared', 'R-local', cond));
  contrasts.push(pairedContrast('R-shared', 'F', cond));
  contrasts.push(pairedContrast('R-shared', 'E', cond));
  contrasts.push(pairedContrast('R-shared', 'A', cond));
  contrasts.push(pairedContrast('R-sham', 'R-shared', cond));
  contrasts.push(pairedContrast('E', 'F', cond));
  contrasts.push(pairedContrast('F-e2e', 'F', cond));
}
const cpu = process.cpuUsage(cpu0);
const summary = {
  config: cfg, arms: ARMS, agg: summaryAgg, contrasts: contrasts.filter(Boolean),
  physical: { wallMs: Date.now() - t0, userCpuMs: cpu.user / 1000, sysCpuMs: cpu.system / 1000, peakRssKB: process.resourceUsage().maxRSS },
  failures,
};
writeFileSync(join(outDir, 'ra1-raw.json.gz'), gzipSync(JSON.stringify(rows)));
writeFileSync(join(outDir, 'ra1-summary.json'), JSON.stringify(summary, null, 1));
writeFileSync(join(outDir, 'failures.json'), JSON.stringify(failures, null, 1));
const hashes = {};
for (const f of ['worlds.mjs', 'search.mjs', 'learn.mjs', 'run.mjs', '../lib/relsem.mjs', '../lib/relsem-alt.mjs', '../lib/evaluator.mjs', '../lib/evaluator-host.mjs', '../lib/identity.mjs', '../lib/resources.mjs', '../lib/freeze.mjs', '../lib/validate.mjs']) {
  try { hashes[f] = sha256(readFileSync(join(here, f))); } catch { }
}
let source = 'none'; try { source = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(); } catch { }
writeFileSync(join(outDir, 'manifest.json'), JSON.stringify({ source, node: process.version, platform: process.platform, config: cfg, hashes }, null, 1));
console.log(JSON.stringify({ contrasts: summary.contrasts.filter(c => c.cond === 'C2' && c.armA === 'R-shared' && c.armB === 'R-local'), physical: summary.physical }, null, 1));