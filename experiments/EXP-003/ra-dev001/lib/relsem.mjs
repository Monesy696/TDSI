// RA-0/RA-1 relational semantics — PUBLIC interpreter (learner side).
// Typed directed-graph world; bounded relation language shared by ALL groups.
// This implementation uses explicit pair-set operations. The independent evaluator
// (evaluator-host.mjs) uses relsem-alt.mjs, a DIFFERENT algorithm (boolean matrices).
import { IdentityError } from './identity.mjs';

export class Universe {
  constructor(domain, objects, relations) {
    // objects: [{id,type}], relations: [{name,domain,sig:[srcType|null,dstType|null],pairs:[[a,b],...]}]
    this.domain = domain;
    this.objects = new Map(objects.map(o => [o.id, o.type]));
    this.relations = new Map();
    for (const r of relations) {
      if (r.domain !== domain) throw new IdentityError('RELATION_DOMAIN', `${r.name} declared ${r.domain} in universe ${domain}`);
      const pairs = new Set();
      for (const [a, b] of r.pairs) {
        if (!this.objects.has(a) || !this.objects.has(b)) throw new IdentityError('ILLEGAL_PAIR', `${r.name}: ${a}|${b}`);
        if (r.sig[0] && this.objects.get(a) !== r.sig[0]) throw new IdentityError('PAIR_TYPE', `${r.name} src ${a}`);
        if (r.sig[1] && this.objects.get(b) !== r.sig[1]) throw new IdentityError('PAIR_TYPE', `${r.name} dst ${b}`);
        pairs.add(a + '|' + b);
      }
      this.relations.set(r.name, { domain: r.domain, sig: r.sig, pairs });
    }
  }
  typeOf(id) { return this.objects.get(id); }
  relationDomain(name) { const r = this.relations.get(name); return r ? r.domain : undefined; }
}

const MAX_PAIRS = 200000; // hard expansion bound on intermediate results

function guard(set) { if (set.size > MAX_PAIRS) throw new IdentityError('EXPANSION_LIMIT', `pair set >${MAX_PAIRS}`); return set; }

// evalExpr returns Set of "a|b". ledger optional; when present every logical step is charged.
export function evalExpr(expr, u, ledger) {
  const ch = (op, n = 1) => { if (ledger) ledger.charge(op, n); };
  function rec(e) {
    ch('expr_node_eval');
    switch (e.op) {
      case 'base': {
        if (e.domain && e.domain !== u.domain) throw new IdentityError('RELATION_DOMAIN', `${e.rel} qualified ${e.domain} in universe ${u.domain}`);
        const r = u.relations.get(e.rel);
        if (!r) throw new IdentityError('UNKNOWN_RELATION', e.rel);
        return new Set(r.pairs);
      }
      case 'id': {
        const s = new Set();
        for (const [id, t] of u.objects) { ch('rel_filter_test'); if (!e.type || t === e.type) s.add(id + '|' + id); }
        return guard(s);
      }
      case 'inverse': {
        const inner = rec(e.c); const s = new Set();
        for (const p of inner) { ch('rel_inverse_pair'); const [a, b] = p.split('|'); s.add(b + '|' + a); }
        return guard(s);
      }
      case 'compose': {
        const L = rec(e.l), R = rec(e.r); const s = new Set();
        // index R by source
        const bySrc = new Map();
        for (const p of R) { const [b, c] = p.split('|'); if (!bySrc.has(b)) bySrc.set(b, []); bySrc.get(b).push(c); }
        for (const p of L) {
          const [a, b] = p.split('|');
          const tails = bySrc.get(b) || [];
          ch('rel_join_step', 1 + tails.length);
          for (const c of tails) s.add(a + '|' + c);
        }
        return guard(s);
      }
      case 'union': {
        const L = rec(e.l), R = rec(e.r); const s = new Set(L);
        for (const p of R) { ch('rel_set_op_elem'); s.add(p); }
        return guard(s);
      }
      case 'inter': {
        const L = rec(e.l), R = rec(e.r); const s = new Set();
        for (const p of L) { ch('rel_set_op_elem'); if (R.has(p)) s.add(p); }
        return guard(s);
      }
      case 'filter': {
        const inner = rec(e.c); const s = new Set();
        for (const p of inner) {
          ch('rel_filter_test');
          const [a, b] = p.split('|');
          const t = e.side === 'src' ? u.typeOf(a) : u.typeOf(b);
          if (t === e.type) s.add(p);
        }
        return guard(s);
      }
      default: throw new IdentityError('UNKNOWN_OP', e.op);
    }
  }
  return rec(expr);
}

export function pairsOf(set) { return [...set].map(p => p.split('|')).sort((x, y) => x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : x[1] < y[1] ? -1 : 1); }