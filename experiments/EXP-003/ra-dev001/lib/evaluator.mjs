// RA-0 evaluator CLIENT — used by the learning process. Spawns the independent host
// process; all ground truth stays there. Charges the caller's ledger per call.
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));

export class EvaluatorClient {
  constructor(configPath, ledger, caller = 'learner') {
    // ledger is swappable per task (charges follow the active task budget)
    this.ledger = ledger; this.caller = caller; this.nextId = 1;
    this.pending = new Map();
    this.proc = spawn(process.execPath, [join(here, 'evaluator-host.mjs'), configPath], { stdio: ['pipe', 'pipe', 'inherit'] });
    this.rl = createInterface({ input: this.proc.stdout });
    this.rl.on('line', line => {
      let m; try { m = JSON.parse(line); } catch { return; }
      const p = this.pending.get(m.id);
      if (p) { this.pending.delete(m.id); p(m); }
    });
    this.ready = this._req({ op: 'hello' });
  }
  _req(body) {
    const id = this.nextId++;
    return new Promise((res, rej) => {
      const timer = setTimeout(() => { this.pending.delete(id); rej(new Error('EVALUATOR_TIMEOUT id=' + id + ' op=' + body.op)); }, 30000);
      this.pending.set(id, m => { clearTimeout(timer); res(m); });
      this.proc.stdin.write(JSON.stringify({ id, caller: this.caller, ...body }) + '\n');
    });
  }
  async publicInfo() { return this.ready; }
  async validate(expr, targetId) {
    this.ledger.charge('evaluator_validate');
    const r = await this._req({ op: 'validate', expr, targetId });
    if (!r.ok) return { ok: false, error: r.error, detail: r.detail };
    return { ok: true, equal: r.equal };
  }
  async query(targetId, input) {
    this.ledger.charge('membership_query');
    const r = await this._req({ op: 'query', targetId, input });
    if (!r.ok) return { ok: false, error: r.error };
    return { ok: true, answer: r.answer };
  }
  close() { this.proc.stdin.end(); this.rl.close(); }
}