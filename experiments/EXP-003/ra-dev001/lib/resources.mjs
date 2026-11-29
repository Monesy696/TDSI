// RA-0 resource ledger: per-operation proxy units (defined, not bits-as-time), physical
// CPU/wall/peak-RSS, hard budget enforcement with interruption, checkpoint recovery.
// Fixes ACG review §2.6: separate probe vs deployment vs learning ledgers; hard limits
// are enforced mid-run, not just observed afterwards.

// Operation cost table (proxy units). Every counted operation is named here; the unit
// is "one defined logical operation", NOT CPU time and NOT bits.
export const OP_COSTS = Object.freeze({
  rel_join_step: 1,        // one (a,b),(b,c) pair probe in composition
  rel_inverse_pair: 1,     // one pair reversal
  rel_set_op_elem: 1,      // one element test in union/intersect
  rel_filter_test: 1,      // one type/attr predicate test
  expr_node_eval: 1,       // one expression node evaluation
  bind_check: 1,           // one parameter binding validation
  candidate_form: 8,       // forming one candidate expression (fixed fee)
  evaluator_validate: 16,  // one independent-evaluator full-domain validation call
  membership_query: 4,     // one billed target-output query
  index_insert: 2,
  index_lookup: 1,
  expand_node: 1,
  maintain_entry: 2,       // per-entry per-round maintenance
  store_entry: 4,          // one-time persistence fee per entry
});

export class BudgetInterrupt extends Error {
  constructor(ledger, op) { super(`BUDGET_EXCEEDED at ${op}: ${ledger.spent}/${ledger.hardLimit}`); this.ledger = ledger; this.op = op; }
}

export class Ledger {
  constructor(name, hardLimit) {
    this.name = name; this.hardLimit = hardLimit;
    this.spent = 0; this.counts = {}; this.interrupted = false;
    this.t0 = Date.now(); this.cpu0 = process.cpuUsage();
    this.checkpoints = [];
  }
  // charge throws BEFORE exceeding the hard limit; the interrupted run keeps its ledger.
  charge(op, n = 1) {
    const unit = OP_COSTS[op];
    if (unit === undefined) throw new Error(`UNDEFINED_OP: ${op}`);
    const cost = unit * n;
    if (this.spent + cost > this.hardLimit) {
      this.interrupted = true;
      this.counts[op + '__rejected'] = (counts(this, op + '__rejected')) + n;
      throw new BudgetInterrupt(this, op);
    }
    this.spent += cost;
    this.counts[op] = (this.counts[op] || 0) + n;
    return cost;
  }
  checkpoint(state) {
    const cp = { spent: this.spent, counts: { ...this.counts }, state };
    this.checkpoints.push(cp);
    return this.checkpoints.length - 1;
  }
  // recovery: resume from a checkpoint into a NEW ledger with the same hard limit;
  // spent carries over — recovery never refunds budget.
  static recover(old, cpIndex, newName) {
    const cp = old.checkpoints[cpIndex];
    if (!cp) throw new Error('NO_CHECKPOINT');
    const l = new Ledger(newName || old.name + '-recovered', old.hardLimit);
    l.spent = cp.spent; l.counts = { ...cp.counts };
    l.recoveredFrom = { ledger: old.name, cpIndex, spent: cp.spent };
    return { ledger: l, state: cp.state };
  }
  physical() {
    const cpu = process.cpuUsage(this.cpu0);
    return {
      wallMs: Date.now() - this.t0,
      userCpuMs: cpu.user / 1000, sysCpuMs: cpu.system / 1000,
      peakRssKB: process.resourceUsage().maxRSS,
      proxyUnits: this.spent, hardLimit: this.hardLimit, interrupted: this.interrupted,
    };
  }
}
function counts(l, k) { return l.counts[k] || 0; }

// Separate ledgers per phase; a run reports all of them, never a single merged number.
export class RunResources {
  constructor(limits) { // {learning, probe, deploy}
    this.learning = new Ledger('learning', limits.learning);
    this.probe = new Ledger('probe', limits.probe);
    this.deploy = new Ledger('deploy', limits.deploy);
  }
  report() {
    return { learning: this.learning.physical(), probe: this.probe.physical(), deploy: this.deploy.physical(),
      counts: { learning: this.learning.counts, probe: this.probe.counts, deploy: this.deploy.counts } };
  }
}