import assert from 'node:assert/strict';
import { pack, raw, select, unpack, sha } from './mdl.mjs';
import { compare, freezePool, meter, runBlock, total } from './value.mjs';

const child = ['inc', ['inc', ['x']]];
const parent = ['dec', child];
const corpus = Array.from({ length: 12 }, () => parent);
const capacity = { maxEntries: 2, maxDictionaryBytes: 6 };
const observations = {};
const control = (id, run) => {
  try { observations[id] = { ok: true, value: run() }; }
  catch (e) { observations[id] = { ok: false, error: String(e?.stack ?? e) }; }
};
control('s4-nested-overlap', () => {
  const both = pack(corpus, [parent, child]);
  const data = unpack(both.hex, both.padding);
  assert.deepEqual(data.corpus, corpus);
  assert.deepEqual(data.dict, [parent, child]);
  assert(both.references.every(refs => refs.length === 1 && refs[0].path === '' && refs[0].id === 0));
  const natural = select(corpus, [parent, child], capacity);
  assert.deepEqual(natural.dict, [parent]);
  assert(natural.data.bitLength < both.bitLength);
  return { both, natural };
});
control('s4-empty-natural-selection', () => {
  const single = [['x']];
  const natural = select(single, [parent, child], capacity);
  const forced = select(single, [parent, child], { ...capacity, exactEntries: true });
  assert.deepEqual(natural.dict, []);
  assert.equal(forced.dict.length, 2);
  assert(forced.data.bitLength > natural.data.bitLength);
  assert.throws(() => unpack(natural.data.hex + 'ff', natural.data.padding), /padding|trailing/);
  return { natural, forced };
});

const noRefs = freezePool([]);
const train = [{ id: 'source-a', examples: [[0, 2], [1, 3]], full: [2, 3, 4] }];
const trainResult = runBlock(train, noRefs, 'removed', 64);
const accepted = trainResult.rows[0];
const entry = { id: 'candidate-a', version: 1, deps: [], expr: accepted.expr,
  provenance: { task: accepted.id, acceptedHash: sha(accepted.expr), traceHash: sha(accepted.trace) } };
const snapshot = freezePool([entry]);
const history = [
  { id: 'history-a', examples: [[1, 3]], full: [2, 3, 4] },
  { id: 'history-b', examples: [[2, 4]], full: [0, 2, 4] }
];
const future = [
  { id: 'future-a', examples: [[0, 2]], full: [2, 3, 4] },
  { id: 'future-b', examples: [[2, 4]], full: [0, 2, 4] },
  { id: 'future-c', examples: [[1, 1]], full: [0, 1, 2] },
  { id: 'future-d', examples: [[0, 9]], full: [9, 9, 9] }
];
const h0 = runBlock(history, snapshot, 'removed', 96), h1 = runBlock(history, snapshot, 'macro', 96);
const acquisition = { ...meter(), formation: trainResult.spent, estimate: h0.spent + h1.spent,
  maintain: raw(entry.expr).length / 3 };
const base = runBlock(future, snapshot, 'removed', 256);
const macro = runBlock(future, snapshot, 'macro', 256, acquisition);
const equivalent = runBlock(future, snapshot, 'equivalent', 256, acquisition);

control('s4-actual-source-and-equivalent-slot', () => {
  assert(accepted.correct);
  assert.deepEqual(entry.expr, child);
  assert.equal(entry.provenance.traceHash, sha(accepted.trace));
  assert(macro.rows.some(r => r.trace.some(x => x.ref === entry.id)));
  assert(base.rows.every(r => r.trace.every(x => x.slot !== entry.id)));
  assert(equivalent.rows.some(r => r.trace.some(x => x.slot === entry.id && x.ref === null)));
  const squash = r => ({ ...r, rows: r.rows.map(row => ({ ...row,
    trace: row.trace.map(({ ref: _, ...trace }) => trace) })) });
  assert.deepEqual(squash(macro), squash(equivalent));
  assert.notDeepEqual(base.rows.map(x => x.trace), equivalent.rows.map(x => x.trace));
  return { trainResult, snapshot, base, macro, equivalent };
});
control('s4-signed-all-opportunity', () => {
  const estimate = compare(h0, h1);
  const delta = compare(base, macro);
  assert.equal(delta.opportunities, future.length);
  assert(delta.delta.some(r => r.dCost > 0));
  assert(delta.delta.some(r => r.dCost < 0));
  assert(delta.delta.some(r => r.dWrong < 0 && r.dSuccess < 0));
  assert(delta.delta.some(r => r.base === 'abstain' && r.treatment === 'abstain'));
  assert.equal(delta.dAcquisition, -total(acquisition));
  assert.equal(delta.allCost, base.spent - macro.spent);
  return { historyReplay: { h0, h1, estimate }, delta };
});
control('s4-invalid-dependency-and-cumulative-limit', () => {
  assert.throws(() => freezePool([entry, { ...entry, id: 'child', deps: [{ id: entry.id, version: 99 }] }]),
    /dependency version mismatch/);
  const limited = runBlock(future, snapshot, 'macro', total(acquisition) + 2, acquisition);
  assert(limited.rows.every(x => x.status === 'budget'));
  assert(limited.spent <= total(acquisition) + 2);
  assert.throws(() => compare({ ...base, snapshotHash: 'different' }, macro), /incomparable/);
  return { limited };
});

const ok = Object.values(observations).every(x => x.ok);
process.stdout.write(JSON.stringify({ runId: 'EXP004-W00-S4-DEV001', stage: 'deterministic-construct', ok, observations }, null, 2) + '\n');
if (!ok) process.exitCode = 1;
