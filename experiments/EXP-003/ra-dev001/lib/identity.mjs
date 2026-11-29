// RA-0 qualified identity: domain / type / semantic version / params / dependency versions.
// Fixes ACG review §2.5: same-named primitives in different domains (old two-domain "D")
// must NOT resolve by name alone. Illegal bindings fail explicitly; no partial nulls.
import { createHash } from 'node:crypto';

export class IdentityError extends Error {
  constructor(code, detail) { super(`${code}: ${detail}`); this.code = code; this.detail = detail; }
}

// A qualified primitive id is a full record; name alone is never a key.
export function primId(domain, name, semver, type) {
  if (!domain || !name || !semver || !type) throw new IdentityError('INCOMPLETE_ID', JSON.stringify({ domain, name, semver, type }));
  if (!/^\d+\.\d+\.\d+$/.test(semver)) throw new IdentityError('BAD_SEMVER', semver);
  return Object.freeze({ domain, name, semver, type });
}
export function idKey(id) { return `${id.domain}::${id.name}@${id.semver}::${id.type}`; }

// Registry of primitives per domain. Lookup requires domain+name+semver+type match.
export class PrimitiveRegistry {
  constructor() { this.map = new Map(); }
  register(id, impl, paramSpec) {
    const k = idKey(id);
    if (this.map.has(k)) throw new IdentityError('DUPLICATE', k);
    this.map.set(k, Object.freeze({ id, impl, paramSpec: paramSpec || [] }));
    return k;
  }
  // resolve requires the FULL qualified id. A bare name or wrong domain throws.
  resolve(id) {
    if (!id || typeof id !== 'object' || !id.domain || !id.name || !id.semver || !id.type)
      throw new IdentityError('UNQUALIFIED_LOOKUP', JSON.stringify(id));
    const e = this.map.get(idKey(id));
    if (!e) throw new IdentityError('UNKNOWN_PRIMITIVE', idKey(id));
    return e;
  }
  // explicit negative path: name-only cross-domain resolution is rejected
  resolveByName(name) { throw new IdentityError('NAME_ONLY_FORBIDDEN', name); }
}

// Abstraction entry: qualified id + body referencing qualified dependency ids + param binding spec.
export function abstraction(id, deps, body, paramSpec) {
  if (!Array.isArray(deps)) throw new IdentityError('BAD_DEPS', 'deps must be array of qualified ids');
  for (const d of deps) if (!d || !d.domain || !d.name || !d.semver || !d.type)
    throw new IdentityError('UNQUALIFIED_DEP', JSON.stringify(d));
  return Object.freeze({ id, deps: Object.freeze(deps.map(idKey)), body, paramSpec: paramSpec || [] });
}

// Validate a binding of actual arguments to a param spec. Returns {ok:true,bindings} or
// throws IdentityError — never returns partial/null entries.
// paramSpec entries: {name, kind:'object'|'relation'|'int', domain?, type?, min?, max?}
export function bindParams(paramSpec, args, universe) {
  const bindings = {};
  if (args === null || typeof args !== 'object') throw new IdentityError('ILLEGAL_BINDING', 'args must be object');
  for (const p of paramSpec) {
    if (!(p.name in args)) throw new IdentityError('MISSING_PARAM', p.name);
    const v = args[p.name];
    if (p.kind === 'int') {
      if (!Number.isInteger(v)) throw new IdentityError('ILLEGAL_BINDING', `${p.name} not int: ${v}`);
      if (p.min !== undefined && v < p.min) throw new IdentityError('BINDING_RANGE', `${p.name}<${p.min}`);
      if (p.max !== undefined && v > p.max) throw new IdentityError('BINDING_RANGE', `${p.name}>${p.max}`);
    } else if (p.kind === 'object') {
      if (!universe.objects.has(v)) throw new IdentityError('ILLEGAL_BINDING', `${p.name} not in universe: ${v}`);
      if (p.type && universe.typeOf(v) !== p.type) throw new IdentityError('BINDING_TYPE', `${p.name} type ${universe.typeOf(v)} != ${p.type}`);
    } else if (p.kind === 'relation') {
      if (!universe.relations.has(v)) throw new IdentityError('ILLEGAL_BINDING', `${p.name} unknown relation: ${v}`);
      if (p.domain && universe.relationDomain(v) !== p.domain) throw new IdentityError('BINDING_DOMAIN', `${p.name} domain mismatch`);
    } else throw new IdentityError('BAD_SPEC', p.kind);
    bindings[p.name] = v;
  }
  for (const k of Object.keys(args)) if (!paramSpec.some(p => p.name === k))
    throw new IdentityError('EXTRA_PARAM', k);
  return { ok: true, bindings };
}

// Dependency DAG checks over abstraction library entries.
export function checkDAG(entries) {
  const byKey = new Map(entries.map(e => [idKey(e.id), e]));
  const state = new Map(); // 0=unvisited 1=visiting 2=done
  const order = [];
  function visit(k, path) {
    const s = state.get(k) || 0;
    if (s === 1) throw new IdentityError('DEPENDENCY_CYCLE', [...path, k].join(' -> '));
    if (s === 2) return;
    const e = byKey.get(k);
    if (!e) throw new IdentityError('MISSING_DEPENDENCY', `${path.join(' -> ')} needs ${k}`);
    state.set(k, 1);
    for (const d of e.deps) visit(d, [...path, k]);
    state.set(k, 2); order.push(k);
  }
  for (const e of entries) visit(idKey(e.id), []);
  return order; // topological order, leaves first
}

// Expand an abstraction body to primitive-only form with a hard expansion budget.
// body: nested {op:'call', id, args} | {op:'prim', id, args} | {op:'compose'|'inverse'|..., children}
// deps resolved through library; version mismatch between recorded dep key and library entry fails.
export function expand(entry, library, budget = { maxNodes: 10000 }) {
  const byKey = new Map(library.map(e => [idKey(e.id), e]));
  let nodes = 0;
  function rec(node, depth, owner) {
    if (++nodes > budget.maxNodes) throw new IdentityError('EXPANSION_LIMIT', `>${budget.maxNodes} nodes`);
    if (depth > 64) throw new IdentityError('EXPANSION_DEPTH', '>64');
    if (node.op === 'prim' || node.op === 'base' || node.op === 'id') return node;
    if (node.op === 'call') {
      const k = idKey(node.id);
      const dep = byKey.get(k);
      if (!dep) throw new IdentityError('MISSING_DEPENDENCY', k);
      if (!owner.deps.includes(k)) throw new IdentityError('UNDECLARED_DEP', `${idKey(owner.id)} uses ${k} not in deps`);
      return rec(dep.body, depth + 1, dep);
    }
    if (node.op === 'inverse' || node.op === 'filter') return { ...node, c: rec(node.c, depth + 1, owner) };
    if (node.op === 'compose' || node.op === 'union' || node.op === 'inter')
      return { ...node, l: rec(node.l, depth + 1, owner), r: rec(node.r, depth + 1, owner) };
    if (Array.isArray(node.children)) return { ...node, children: node.children.map(c => rec(c, depth + 1, owner)) };
    throw new IdentityError('UNKNOWN_OP', node.op);
  }
  const out = rec(entry.body, 0, entry);
  return { tree: out, nodes };
}

// Version-scoped cache: keys include dependency semvers; bumping any dependency version
// invalidates affected entries.
export class VersionedCache {
  constructor() { this.map = new Map(); this.invalidations = 0; }
  static key(entry) {
    const h = createHash('sha256');
    h.update(idKey(entry.id)); h.update('|'); h.update(entry.deps.join(','));
    h.update('|'); h.update(JSON.stringify(entry.body));
    return h.digest('hex');
  }
  get(entry) { return this.map.get(VersionedCache.key(entry)); }
  set(entry, value) { this.map.set(VersionedCache.key(entry), value); }
  // bump a primitive/abstraction version: every cache entry whose id or deps reference
  // domain::name at the OLD version is dropped.
  bumpVersion(domain, name, oldSemver, newSemver) {
    const oldTok = `${domain}::${name}@${oldSemver}::`;
    let dropped = 0;
    for (const [k, v] of this.map) {
      const e = v.entry;
      const refs = [idKey(e.id), ...e.deps];
      if (refs.some(r => r.startsWith(oldTok))) { this.map.delete(k); dropped++; }
    }
    this.invalidations += dropped;
    return { dropped, oldSemver, newSemver };
  }
}