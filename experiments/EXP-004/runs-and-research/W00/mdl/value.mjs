import { raw, sha } from './mdl.mjs';

const A = op => [op, ['x']];
const domain = [0, 1, 2];
const normalize = x => ((x % 5) + 5) % 5;
const keys = ['formation', 'estimate', 'verify', 'maintain', 'invoke'];
export const meter = () => Object.fromEntries(keys.map(key => [key, 0]));
export const total = account => keys.reduce((n, k) => {
  if (!Number.isSafeInteger(account[k]) || account[k] < 0) throw new Error('invalid charges');
  return n + account[k];
}, 0);

export function freezePool(entries) {
  const immutable = v => {
    if (v && typeof v === 'object') {
      Object.values(v).forEach(immutable);
      Object.freeze(v);
    }
    return v;
  };
  const pool = immutable(structuredClone(entries));
  const seen = new Set();
  pool.forEach(({ id, version, deps, expr }) => {
    if (!id || seen.has(id) || !Number.isInteger(version) || version < 1 || !Array.isArray(deps)) throw new Error('bad capability identity');
    seen.add(id);
    raw(expr);
  });
  const lookup = new Map(pool.map(e => [e.id, e]));
  const visiting = new Set();
  const done = new Set();
  function visit(e) {
    if (visiting.has(e.id)) throw new Error('dependency cycle');
    if (done.has(e.id)) return;
    visiting.add(e.id);
    for (const d of e.deps) {
      const actual = lookup.get(d.id);
      if (!actual || d.version !== actual.version) throw new Error('dependency version mismatch');
      visit(actual);
    }
    visiting.delete(e.id);
    done.add(e.id);
  }
  pool.forEach(visit);
  return { pool, hash: sha(pool) };
}

function localEval(t, x, debit) {
  if (!debit()) throw new Error('budget');
  const [op, a, b] = t;
  if (op === 'x') return x;
  const p = localEval(a, x, debit);
  if (op === 'inc') return normalize(p + 1);
  if (op === 'dec') return normalize(p - 1);
  if (op === 'add') return normalize(p + localEval(b, x, debit));
  throw new Error('invalid expression');
}

// Tables are task inputs; independent expected full-domain outputs are never
// provided to this search. Pool actions only precede the same primitive list.
export function solve(packet, snapshot, mode, budget) {
  if (!['macro', 'equivalent', 'removed'].includes(mode) || !Number.isSafeInteger(budget) || budget < 0) throw new Error('invalid condition');
  if (snapshot.hash !== sha(snapshot.pool)) throw new Error('snapshot mismatch');
  const slots = mode === 'removed' ? [] : snapshot.pool.map(e => ({
    slot: e.id, ref: mode === 'macro' ? e.id : null,
    expr: mode === 'macro' ? e.expr : structuredClone(e.expr)
  }));
  const primitiveSlots = [['x'], A('inc'), A('dec'), ['add', ['x'], ['x']], ['inc', A('inc')], ['dec', A('dec')]]
    .map((expr, i) => ({ slot: 'p' + i, ref: null, expr }));
  const costs = meter();
  const trace = [];
  const debit = () => {
    if (costs.invoke === budget) return false;
    costs.invoke++;
    return true;
  };
  for (const { slot, ref, expr } of [...slots, ...primitiveSlots]) {
    if (raw(expr).length / 3 > 3) throw new Error('expanded width exceeded');
    trace.push({ slot, exprHash: sha(expr), ref });
    try {
      if (packet.examples.every(([x, y]) => localEval(expr, x, debit) === y)) {
        return { expr, status: 'submitted', trace, costs };
      }
    } catch (e) {
      if (e.message !== 'budget') throw e;
      return { expr: null, status: 'budget', trace, costs };
    }
  }
  return { expr: null, status: 'abstain', trace, costs };
}

function verify(expr, expected) {
  // Independent compositional table evaluator, not localEval.
  function vector(t) {
    const op = t[0];
    if (op === 'x') return domain;
    const l = vector(t[1]);
    const r = op === 'add' ? vector(t[2]) : [];
    return l.map((v, i) => op === 'inc' ? (v + 1) % 5 :
      op === 'dec' ? (v + 4) % 5 : (v + r[i]) % 5);
  }
  return expr !== null && JSON.stringify(vector(expr)) === JSON.stringify(expected);
}

export function runBlock(world, snapshot, mode, runBudget, acquisition = meter()) {
  let remaining = runBudget - total(acquisition);
  if (!Number.isSafeInteger(remaining) || remaining < 0) throw new Error('acquisition exceeds cap');
  const rows = [];
  for (const { id, examples, full } of world) {
    if (remaining === 0) {
      rows.push({ id, status: 'budget', correct: false, costs: meter(), trace: [], expr: null });
      continue;
    }
    // Reserve one charged external probe whenever a candidate is submitted.
    const run = solve({ examples }, snapshot, mode, remaining - 1);
    if (run.expr !== null) run.costs.verify++;
    remaining -= total(run.costs);
    rows.push({ id, ...run, correct: verify(run.expr, full) });
  }
  return { snapshotHash: snapshot.hash, rows, acquisition, spent: runBudget - remaining };
}

export function compare(base, treatment, perError = 0) {
  if (base.snapshotHash !== treatment.snapshotHash ||
      base.rows.length !== treatment.rows.length ||
      !Number.isFinite(perError) || perError < 0) throw new Error('incomparable');
  const delta = base.rows.map((b, i) => {
    const t = treatment.rows[i];
    if (b.id !== t.id || !b.id) throw new Error('opportunity mismatch');
    return { id: b.id, base: b.status, treatment: t.status, dCost: total(b.costs) - total(t.costs),
      dSuccess: Number(t.correct) - Number(b.correct),
      dWrong: Number(b.status === 'submitted' && !b.correct) - Number(t.status === 'submitted' && !t.correct) };
  });
  if (new Set(delta.map(r => r.id)).size !== delta.length) throw new Error('duplicate opportunity');
  const dAcquisition = total(base.acquisition) - total(treatment.acquisition);
  const allCost = delta.reduce((n, r) => n + r.dCost, dAcquisition);
  if (allCost !== base.spent - treatment.spent) throw new Error('ledger mismatch');
  const dSuccess = delta.reduce((n, r) => n + r.dSuccess, 0);
  const dWrong = delta.reduce((n, r) => n + r.dWrong, 0);
  // Default records dimensioned quantities separately. Caller-supplied weight
  // is meaningful only if explicitly pre-registered and in proxy units.
  return { opportunities: delta.length, delta, dAcquisition, allCost, dSuccess, dWrong,
    ...(perError ? { diagnosticNet: allCost + perError * dWrong } : {}) };
}
