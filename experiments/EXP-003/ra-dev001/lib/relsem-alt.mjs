// INDEPENDENT semantic implementation for the evaluator host.
// Algorithm: boolean adjacency matrices over a fixed sorted object index.
// compose = boolean matrix product; inverse = transpose; union = OR; inter = AND;
// filter = row/col masking; id = masked diagonal. Deliberately NOT sharing code with
// lib/relsem.mjs (the public pair-set interpreter). Cross-checked on hand-computed
// examples and intentional negatives in tests/run-tests.mjs.

export function altEval(expr, world) {
  // world: {objects:[{id,type}], relations:[{name,pairs:[[a,b]]}]}
  const ids = world.objects.map(o => o.id).slice().sort();
  const idx = new Map(ids.map((id, i) => [id, i]));
  const type = new Map(world.objects.map(o => [o.id, o.type]));
  const n = ids.length;
  if (n > 256) throw new Error('ALT_SIZE_LIMIT');

  function zeros() { return Array.from({ length: n }, () => new Uint8Array(n)); }
  function fromPairs(pairs) {
    const M = zeros();
    for (const [a, b] of pairs) {
      if (!idx.has(a) || !idx.has(b)) throw new Error('ALT_ILLEGAL_PAIR ' + a + '|' + b);
      M[idx.get(a)][idx.get(b)] = 1;
    }
    return M;
  }
  function rec(e) {
    switch (e.op) {
      case 'base': {
        if (e.domain && world.domain && e.domain !== world.domain) throw new Error('ALT_DOMAIN_MISMATCH ' + e.rel + ' ' + e.domain + ' != ' + world.domain);
        const r = world.relations.find(r => r.name === e.rel);
        if (!r) throw new Error('ALT_UNKNOWN_RELATION ' + e.rel);
        return fromPairs(r.pairs);
      }
      case 'id': {
        const M = zeros();
        for (let i = 0; i < n; i++) if (!e.type || type.get(ids[i]) === e.type) M[i][i] = 1;
        return M;
      }
      case 'inverse': {
        const A = rec(e.c); const M = zeros();
        for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) M[j][i] = A[i][j];
        return M;
      }
      case 'compose': {
        const A = rec(e.l), B = rec(e.r); const M = zeros();
        for (let i = 0; i < n; i++) for (let k = 0; k < n; k++) if (A[i][k])
          for (let j = 0; j < n; j++) if (B[k][j]) M[i][j] = 1;
        return M;
      }
      case 'union': {
        const A = rec(e.l), B = rec(e.r); const M = zeros();
        for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) M[i][j] = A[i][j] | B[i][j];
        return M;
      }
      case 'inter': {
        const A = rec(e.l), B = rec(e.r); const M = zeros();
        for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) M[i][j] = A[i][j] & B[i][j];
        return M;
      }
      case 'filter': {
        const A = rec(e.c); const M = zeros();
        for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
          const t = e.side === 'src' ? type.get(ids[i]) : type.get(ids[j]);
          M[i][j] = (t === e.type) ? A[i][j] : 0;
        }
        return M;
      }
      default: throw new Error('ALT_UNKNOWN_OP ' + e.op);
    }
  }
  const M = rec(expr);
  const out = [];
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if (M[i][j]) out.push([ids[i], ids[j]]);
  return out; // sorted by construction (ids sorted)
}