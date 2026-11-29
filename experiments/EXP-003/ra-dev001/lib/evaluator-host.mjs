// RA-0 independent evaluator HOST — runs as a separate process.
// Holds hidden worlds + target relations (ground truth). The learning process never
// reads the config; it only sends billed requests over stdin/stdout JSONL.
// Semantics: relsem-alt.mjs (boolean matrices), independent of the public interpreter.
// Every call is appended to an audit log with timestamp and cost.
import { readFileSync, appendFileSync, writeFileSync } from 'node:fs';
import { createInterface } from 'node:readline';
import { altEval } from './relsem-alt.mjs';

const cfgPath = process.argv[2];
if (!cfgPath) { console.error('usage: evaluator-host.mjs <config.json>'); process.exit(2); }
const cfg = JSON.parse(readFileSync(cfgPath, 'utf8'));
// cfg: {logPath, worlds:{worldId:{objects,relations}}, targets:{targetId:{worldId, pairs}}}
const targets = new Map();
for (const [tid, t] of Object.entries(cfg.targets)) {
  targets.set(tid, { worldId: t.worldId, set: new Set(t.pairs.map(([a, b]) => a + '|' + b)) });
}
writeFileSync(cfg.logPath, ''); // fresh audit log
let calls = 0;
function log(rec) { appendFileSync(cfg.logPath, JSON.stringify({ t: Date.now(), ...rec }) + '\n'); }

function handle(req) {
  calls++;
  if (req.op === 'hello') {
    // public schema only: object ids/types and relation names/signatures; NO pairs, NO targets
    const worlds = {};
    for (const [wid, w] of Object.entries(cfg.worlds))
      worlds[wid] = { objects: w.objects, relationNames: w.relations.map(r => ({ name: r.name, sig: r.sig || null })) };
    log({ op: 'hello', caller: req.caller || '?' });
    return { ok: true, worlds, targetIds: [...targets.keys()] };
  }
  if (req.op === 'validate') {
    const t = targets.get(req.targetId);
    if (!t) { log({ op: 'validate', error: 'UNKNOWN_TARGET', targetId: req.targetId }); return { ok: false, error: 'UNKNOWN_TARGET' }; }
    const w = cfg.worlds[t.worldId];
    let got;
    try { got = altEval(req.expr, w); }
    catch (e) { log({ op: 'validate', targetId: req.targetId, rejected: String(e.message), cost: 16 }); return { ok: false, error: 'EVAL_ERROR', detail: String(e.message), cost: 16 }; }
    const gotSet = new Set(got.map(([a, b]) => a + '|' + b));
    let equal = gotSet.size === t.set.size;
    if (equal) for (const p of gotSet) if (!t.set.has(p)) { equal = false; break; }
    log({ op: 'validate', targetId: req.targetId, equal, cost: 16, caller: req.caller || '?' });
    return { ok: true, equal, cost: 16 }; // no mismatch details: prevents ground-truth leakage
  }
  if (req.op === 'query') {
    const t = targets.get(req.targetId);
    if (!t) return { ok: false, error: 'UNKNOWN_TARGET' };
    const [a, b] = req.input;
    const answer = t.set.has(a + '|' + b) ? 1 : 0;
    log({ op: 'query', targetId: req.targetId, input: [a, b], answer, cost: 4, caller: req.caller || '?' });
    return { ok: true, answer, cost: 4 };
  }
  if (req.op === 'stats') { log({ op: 'stats' }); return { ok: true, calls }; }
  return { ok: false, error: 'UNKNOWN_OP' };
}

const rl = createInterface({ input: process.stdin });
rl.on('line', line => {
  let req; try { req = JSON.parse(line); } catch { return; }
  const res = handle(req);
  process.stdout.write(JSON.stringify({ id: req.id, ...res }) + '\n');
});