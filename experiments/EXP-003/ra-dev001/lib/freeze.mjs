// RA-0 freeze & content-hash utilities: canonical JSON, sha256, deep-frozen snapshots,
// contamination checks. Fixed pools/snapshots must be content-hash identical across arms.
import { createHash } from 'node:crypto';

export function canonical(x) {
  if (x === null || typeof x !== 'object') return JSON.stringify(x);
  if (Array.isArray(x)) return '[' + x.map(canonical).join(',') + ']';
  const keys = Object.keys(x).sort();
  return '{' + keys.map(k => JSON.stringify(k) + ':' + canonical(x[k])).join(',') + '}';
}
export function sha256(x) { return createHash('sha256').update(typeof x === 'string' ? x : canonical(x)).digest('hex'); }

export function deepFreeze(o) {
  if (o && typeof o === 'object' && !Object.isFrozen(o)) {
    Object.freeze(o);
    for (const k of Object.keys(o)) deepFreeze(o[k]);
  }
  return o;
}

// A frozen snapshot carries its content hash; any later mutation attempt either throws
// (frozen) or is detected by verify().
export function snapshot(label, payload) {
  const hash = sha256(payload);
  return deepFreeze({ label, hash, payload });
}
export function verifySnapshot(snap) {
  const h = sha256(snap.payload);
  if (h !== snap.hash) throw new Error(`CONTAMINATION: ${snap.label} hash ${h} != recorded ${snap.hash}`);
  return true;
}

// Fixed candidate pool: identity across arms is established by content hash, not by
// "same generator + same seed" claims.
export function fixedPool(candidates) {
  const snap = snapshot('candidate-pool', candidates);
  return snap;
}
export function assertSamePool(a, b) {
  verifySnapshot(a); verifySnapshot(b);
  if (a.hash !== b.hash) throw new Error(`POOL_MISMATCH: ${a.hash} != ${b.hash}`);
  return true;
}