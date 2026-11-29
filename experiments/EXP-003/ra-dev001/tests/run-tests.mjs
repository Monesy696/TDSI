// RA-0 test suite: positive checks AND negative tests that must actually reject.
// Run: node tests/run-tests.mjs  (writes 00-audit/ra0-tests-output.json)
import { writeFileSync, readFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { primId, idKey, PrimitiveRegistry, abstraction, bindParams, checkDAG, expand, VersionedCache, IdentityError } from '../lib/identity.mjs';
import { snapshot, verifySnapshot, fixedPool, assertSamePool, sha256 } from '../lib/freeze.mjs';
import { Ledger, BudgetInterrupt, RunResources, OP_COSTS } from '../lib/resources.mjs';
import { Universe, evalExpr, pairsOf } from '../lib/relsem.mjs';
import { altEval } from '../lib/relsem-alt.mjs';
import { EvaluatorClient } from '../lib/evaluator.mjs';
import { validateCandidate } from '../lib/validate.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const tmp = mkdtempSync(join(tmpdir(), 'ra0-'));
const results = [];
let pass = 0, fail = 0;
function rec(name, kind, ok, detail) { results.push({ name, kind, ok, detail }); ok ? pass++ : fail++; console.log(`${ok ? 'PASS' : 'FAIL'} [${kind}] ${name}${detail ? ' — ' + detail : ''}`); }
function expectThrow(fn, code) { try { fn(); } catch (e) { return e.code === code || String(e.message).includes(code) ? { ok: true, e } : { ok: false, e }; } return { ok: false, e: null }; }

// ---- worlds: two domains with SAME-NAMED primitive D, different semantics (ACG homonym) ----
const objsA = [{ id: 'p1', type: 'P' }, { id: 'p2', type: 'P' }, { id: 'p3', type: 'P' }, { id: 'p4', type: 'P' }, { id: 'q1', type: 'Q' }, { id: 'q2', type: 'Q' }];
const relsA = [
  { name: 'R', domain: 'graphA', sig: ['P', 'Q'], pairs: [['p1', 'q1'], ['p2', 'q1'], ['p3', 'q2']] },
  { name: 'S', domain: 'graphA', sig: ['Q', 'P'], pairs: [['q1', 'p2'], ['q2', 'p4']] },
  { name: 'D', domain: 'graphA', sig: ['P', 'P'], pairs: [['p1', 'p2'], ['p2', 'p3']] }, // D = "next" in graphA
];
const relsB = [
  { name: 'R', domain: 'graphB', sig: ['P', 'Q'], pairs: [['p1', 'q1'], ['p2', 'q1'], ['p3', 'q2']] },
  { name: 'S', domain: 'graphB', sig: ['Q', 'P'], pairs: [['q1', 'p2'], ['q2', 'p4']] },
  { name: 'D', domain: 'graphB', sig: ['P', 'P'], pairs: [['p1', 'p4'], ['p3', 'p1']] }, // D = "jump" in graphB
];
const uA = new Universe('graphA', objsA, relsA);
const uB = new Universe('graphB', objsA, relsB);
const wA = { objects: objsA, relations: relsA }, wB = { objects: objsA, relations: relsB };

const RS = { op: 'compose', l: { op: 'base', rel: 'R' }, r: { op: 'base', rel: 'S' } };
const handRS = [['p1', 'p2'], ['p2', 'p2'], ['p3', 'p4']]; // hand-computed
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// T1 positive: two independent implementations agree with hand computation
{
  const pub = pairsOf(evalExpr(RS, uA));
  const alt = altEval(RS, wA);
  rec('T1 semantics agree + hand example', 'positive', eq(pub, handRS) && eq(alt, handRS), JSON.stringify(pub));
}
// T1b positive: inverse/inter/union/filter/id across both implementations
{
  const exprs = [
    { op: 'inverse', c: { op: 'base', rel: 'R' } },
    { op: 'inter', l: RS, r: { op: 'base', rel: 'D' } },
    { op: 'union', l: { op: 'base', rel: 'R' }, r: { op: 'base', rel: 'S' } },
    { op: 'filter', c: RS, side: 'src', type: 'P' },
    { op: 'id', type: 'Q' },
  ];
  let ok = true; const det = [];
  for (const e of exprs) { const a = pairsOf(evalExpr(e, uA)), b = altEval(e, wA); if (!eq(a, b)) { ok = false; det.push(e.op); } }
  const inter = pairsOf(evalExpr(exprs[1], uA));
  if (!eq(inter, [['p1', 'p2']])) { ok = false; det.push('inter-hand'); }
  rec('T1b all ops cross-implementation + hand inter', 'positive', ok, det.join(','));
}

// ---- evaluator host setup (hidden targets) ----
const cfgPath = join(tmp, 'eval-config.json'), logPath = join(tmp, 'eval-log.jsonl');
writeFileSync(cfgPath, JSON.stringify({
  logPath, worlds: { graphA: { domain: 'graphA', ...wA }, graphB: { domain: 'graphB', ...wB } },
  targets: {
    tRS: { worldId: 'graphA', pairs: handRS },
    tD_A: { worldId: 'graphA', pairs: relsA[2].pairs },
    tD_B: { worldId: 'graphB', pairs: relsB[2].pairs },
  },
}));
const ledger = new Ledger('test', 100000);
const ev = new EvaluatorClient(cfgPath, ledger, 'ra0-tests');
await ev.publicInfo();

// helper candidate factory
const pid = (domain, name) => primId(domain, name, '1.0.0', 'relation');
function cand(name, domain, body, deps = []) { return abstraction(primId(domain, name, '1.0.0', 'relation'), deps, body, []); }
const ctxBase = { universe: uA, library: [], evaluator: ev, targetId: 'tRS', ledger, paramSpec: [], args: {}, maxNodes: 10000 };

// T2 positive: correct candidate passes full pipeline; evaluator actually called
{
  const c = cand('rs', 'graphA', RS);
  const r = await validateCandidate(c, ctxBase);
  const log = readFileSync(logPath, 'utf8').trim().split('\n').map(JSON.parse);
  const called = log.some(l => l.op === 'validate' && l.caller === 'ra0-tests' && l.equal === true);
  rec('T2 correct candidate validated via independent evaluator', 'positive', r.ok && r.equal && called, `equal=${r.equal} logCalls=${log.length}`);
}
// T3 negative: intentionally wrong rule must be rejected (equal=false)
{
  const wrong = { op: 'union', l: RS, r: { op: 'base', rel: 'D' } };
  const r = await validateCandidate(cand('wrong', 'graphA', wrong), ctxBase);
  rec('T3 wrong rule rejected', 'negative', r.ok && r.equal === false, `equal=${r.equal}`);
}
// T4 negative: legal-but-inapplicable — graphB-qualified D candidate against graphA target.
// The independent evaluator must refuse cross-domain name-only evaluation.
{
  const c = cand('d-as-jump', 'graphB', { op: 'base', rel: 'D', domain: 'graphB' });
  const r = await validateCandidate(c, { ...ctxBase, universe: uB, targetId: 'tD_A' });
  const rejected = (!r.ok && r.stage === 'independent') || (r.ok && r.equal === false);
  rec('T4 legal-but-inapplicable structure rejected', 'negative', rejected, JSON.stringify({ ok: r.ok, stage: r.stage, code: r.code, equal: r.equal }));
}
// T5 negative: illegal binding fails explicitly, no table produced
{
  const spec = [{ name: 'x', kind: 'object', type: 'P' }];
  const r = await validateCandidate(cand('b', 'graphA', RS), { ...ctxBase, paramSpec: spec, args: { x: 'p9' } });
  rec('T5 illegal binding explicit failure', 'negative', !r.ok && r.stage === 'binding' && r.code === 'ILLEGAL_BINDING', JSON.stringify(r));
}
// T5b negative: missing / extra params
{
  const spec = [{ name: 'x', kind: 'object' }];
  const r1 = expectThrow(() => bindParams(spec, {}, uA), 'MISSING_PARAM');
  const r2 = expectThrow(() => bindParams(spec, { x: 'p1', y: 'p2' }, uA), 'EXTRA_PARAM');
  const r3 = expectThrow(() => bindParams([{ name: 'k', kind: 'int', min: 0, max: 3 }], { k: 9 }, uA), 'BINDING_RANGE');
  rec('T5b missing/extra/range params rejected', 'negative', r1.ok && r2.ok && r3.ok);
}
// T6 negative: D homonym — name-only resolution forbidden; domains give different semantics
{
  const reg = new PrimitiveRegistry();
  const dA = pid('graphA', 'D'), dB = pid('graphB', 'D');
  reg.register(dA, 'next', []); reg.register(dB, 'jump', []);
  const byName = expectThrow(() => reg.resolveByName('D'), 'NAME_ONLY_FORBIDDEN');
  const unqual = expectThrow(() => reg.resolve({ name: 'D' }), 'UNQUALIFIED_LOOKUP');
  const okA = reg.resolve(dA).impl === 'next', okB = reg.resolve(dB).impl === 'jump';
  const dPairsA = pairsOf(evalExpr({ op: 'base', rel: 'D' }, uA)), dPairsB = pairsOf(evalExpr({ op: 'base', rel: 'D' }, uB));
  const crossDomain = expectThrow(() => new Universe('graphA', objsA, relsB), 'RELATION_DOMAIN');
  rec('T6 D homonym: qualified-only resolution, cross-domain rejected', 'negative', byName.ok && unqual.ok && okA && okB && !eq(dPairsA, dPairsB) && crossDomain.ok);
}
// T7 negative: dependency cycle
{
  const x = abstraction(pid('graphA', 'X'), [pid('graphA', 'Y')], { op: 'call', id: pid('graphA', 'Y'), args: {} });
  const y = abstraction(pid('graphA', 'Y'), [pid('graphA', 'X')], { op: 'call', id: pid('graphA', 'X'), args: {} });
  const r = expectThrow(() => checkDAG([x, y]), 'DEPENDENCY_CYCLE');
  rec('T7 dependency cycle rejected', 'negative', r.ok);
}
// T8 negative: missing dependency
{
  const x = abstraction(pid('graphA', 'X'), [pid('graphA', 'Z')], { op: 'base', rel: 'R' });
  const r = expectThrow(() => checkDAG([x]), 'MISSING_DEPENDENCY');
  rec('T8 missing dependency rejected', 'negative', r.ok);
}
// T9 negative: expansion limit + undeclared dependency
{
  let body = { op: 'base', rel: 'R' }; const entries = [];
  for (let i = 0; i < 40; i++) {
    const id = pid('graphA', 'L' + i);
    const deps = i === 0 ? [] : [pid('graphA', 'L' + (i - 1))];
    body = i === 0 ? body : { op: 'call', id: pid('graphA', 'L' + (i - 1)), args: {} };
    entries.push(abstraction(id, deps, body));
  }
  const top = entries[entries.length - 1];
  const r1 = expectThrow(() => expand(top, entries, { maxNodes: 20 }), 'EXPANSION_LIMIT');
  const undecl = abstraction(pid('graphA', 'U'), [], { op: 'call', id: pid('graphA', 'L0'), args: {} });
  const r2 = expectThrow(() => expand(undecl, entries, { maxNodes: 10000 }), 'UNDECLARED_DEP');
  rec('T9 expansion limit + undeclared dep rejected', 'negative', r1.ok && r2.ok);
}
// T10 positive+negative: version bump invalidates dependent cache entries
{
  const cache = new VersionedCache();
  const dA = pid('graphA', 'D');
  const e1 = abstraction(pid('graphA', 'usesD'), [dA], { op: 'call', id: dA, args: {} });
  cache.set(e1, { entry: e1, value: 42 });
  const before = cache.get(e1) !== undefined;
  const inv = cache.bumpVersion('graphA', 'D', '1.0.0', '1.0.1');
  const after = cache.get(e1) === undefined;
  rec('T10 version bump invalidates cache', 'positive', before && after && inv.dropped === 1, JSON.stringify(inv));
}
// T11 negative: evaluator rejects illegal pairs inside expression
{
  const badWorld = { objects: objsA, relations: [{ name: 'BAD', pairs: [['p1', 'ghost']] }] };
  const cfg2 = join(tmp, 'cfg2.json'), log2 = join(tmp, 'log2.jsonl');
  writeFileSync(cfg2, JSON.stringify({ logPath: log2, worlds: { bad: badWorld }, targets: { tBad: { worldId: 'bad', pairs: [] } } }));
  const ev2 = new EvaluatorClient(cfg2, ledger, 'ra0-neg');
  await ev2.publicInfo();
  const r = await ev2.validate({ op: 'base', rel: 'BAD' }, 'tBad');
  const log = readFileSync(log2, 'utf8').trim().split('\n').map(JSON.parse);
  ev2.close();
  rec('T11 evaluator rejects illegal pair world', 'negative', !r.ok && r.error === 'EVAL_ERROR' && log.some(l => l.rejected));
}
// T12 negative: stale dependency version fails expansion
{
  const old = pid('graphA', 'D'); // 1.0.0
  const newD = primId('graphA', 'D', '1.0.1', 'relation');
  const lib = [abstraction(newD, [], { op: 'base', rel: 'D' })];
  const e = abstraction(pid('graphA', 'stale'), [old], { op: 'call', id: old, args: {} });
  const r = expectThrow(() => expand(e, lib), 'MISSING_DEPENDENCY');
  rec('T12 stale dep version rejected', 'negative', r.ok);
}
// T13 pool identity by content hash + contamination detection
{
  const p1 = fixedPool([{ id: 'a', body: RS }, { id: 'b', body: { op: 'base', rel: 'D' } }]);
  const p2 = fixedPool([{ id: 'a', body: RS }, { id: 'b', body: { op: 'base', rel: 'D' } }]);
  const same = assertSamePool(p1, p2);
  const tampered = { label: 'candidate-pool', hash: p1.hash, payload: [{ id: 'a', body: RS }] };
  const r = expectThrow(() => verifySnapshot(tampered), 'CONTAMINATION');
  let frozenHeld = false;
  try { p1.payload[0].id = 'hacked'; } catch { frozenHeld = true; }
  if (!frozenHeld) frozenHeld = p1.payload[0].id === 'a'; // non-strict silent fail also acceptable if hash still verifies
  rec('T13 pool hash identity + contamination detected', 'positive', same && r.ok && verifySnapshot(p1));
}
// T14 hard budget interruption mid-run, never exceeds limit
{
  const l = new Ledger('tight', 50);
  let interrupted = false, charges = 0;
  try { for (let i = 0; i < 1000; i++) { l.charge('rel_join_step'); charges++; } }
  catch (e) { interrupted = e instanceof BudgetInterrupt; }
  rec('T14 hard budget interrupt', 'negative', interrupted && l.spent <= 50 && l.interrupted && charges === 50, `spent=${l.spent} charges=${charges}`);
}
// T15 checkpoint recovery carries spent budget (no refund)
{
  const l = new Ledger('run', 100);
  for (let i = 0; i < 30; i++) l.charge('rel_join_step');
  const cp = l.checkpoint({ step: 30 });
  for (let i = 0; i < 10; i++) l.charge('rel_join_step');
  const { ledger: l2, state } = Ledger.recover(l, cp, 'run-recovered');
  let hit = false;
  try { for (let i = 0; i < 1000; i++) l2.charge('rel_join_step'); } catch (e) { hit = e instanceof BudgetInterrupt; }
  rec('T15 recovery no-refund + re-interrupt', 'positive', state.step === 30 && l2.spent <= 100 && hit && l2.recoveredFrom.spent === 30, `spent=${l2.spent}`);
}
// T16 undefined operation rejected (ledger cannot silently undercount)
{
  const l = new Ledger('x', 100);
  const r = expectThrow(() => l.charge('free_lunch'), 'UNDEFINED_OP');
  rec('T16 undefined op rejected', 'negative', r.ok);
}
// T17 mandatory evaluator: pipeline without evaluator fails
{
  const r = await validateCandidate(cand('noev', 'graphA', RS), { ...ctxBase, evaluator: null });
  rec('T17 missing independent evaluator fails', 'negative', !r.ok && r.code === 'NO_EVALUATOR');
}
// T18 physical + separated ledgers report
{
  const rr = new RunResources({ learning: 1000, probe: 500, deploy: 500 });
  rr.learning.charge('candidate_form'); rr.probe.charge('membership_query'); rr.deploy.charge('index_lookup');
  const rep = rr.report();
  const ok = rep.learning.proxyUnits === OP_COSTS.candidate_form && rep.probe.proxyUnits === OP_COSTS.membership_query
    && rep.deploy.proxyUnits === OP_COSTS.index_lookup
    && typeof rep.learning.peakRssKB === 'number' && typeof rep.learning.userCpuMs === 'number' && typeof rep.learning.wallMs === 'number';
  rec('T18 separated ledgers + physical metrics', 'positive', ok);
}
// T19 membership queries billed + logged + correct against hidden target
{
  const before = ledger.spent;
  const q1 = await ev.query('tRS', ['p1', 'p2']); // in target
  const q2 = await ev.query('tRS', ['p4', 'p1']); // not in target
  const log = readFileSync(logPath, 'utf8').trim().split('\n').map(JSON.parse);
  const ok = q1.answer === 1 && q2.answer === 0 && ledger.spent - before === 8 && log.filter(l => l.op === 'query').length >= 2;
  rec('T19 billed membership queries correct', 'positive', ok);
}
// T20 hello leaks no pairs / no target pairs
{
  const info = await ev.publicInfo();
  const s = JSON.stringify(info);
  const ok = !s.includes('p1|p2') && info.worlds.graphA.relationNames.every(r => !('pairs' in r));
  rec('T20 public info contains no ground truth', 'negative', ok);
}

ev.close();
const out = { suite: 'RA-0', pass, fail, total: results.length, results, tmpDir: tmp };
writeFileSync(join(here, '..', '00-audit', 'ra0-tests-output.json'), JSON.stringify(out, null, 1));
console.log(`\nRA-0 tests: ${pass}/${results.length} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);