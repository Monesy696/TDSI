import { createHash } from 'node:crypto';

export const sha = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');
const spec = Object.freeze({ x: 0, inc: 1, dec: 1, add: 2 });
const tags = ['x', 'inc', 'dec', 'add', '@'];
const fixed = (n, width) => {
  if (!Number.isInteger(n) || n < 0 || n >= 2 ** width) throw new RangeError('field does not fit');
  return width === 0 ? '' : n.toString(2).padStart(width, '0');
};
const tag = op => fixed(tags.indexOf(op), 3);
const exact = (a, b) => JSON.stringify(a) === JSON.stringify(b);
export function raw(ast) {
  const op = ast?.[0];
  if (!Array.isArray(ast) || !Object.hasOwn(spec, op) || ast.length !== 1 + spec[op]) throw new Error('invalid AST');
  return tag(op) + ast.slice(1).map(raw).join('');
}
const widthFor = n => n < 2 ? 0 : Math.ceil(Math.log2(n));

// Tree DP: at a node either replace its whole subtree or independently
// encode its children. A referenced node cannot have referenced descendants.
function cover(ast, dict, path = '') {
  const children = ast.slice(1).map((n, i) => cover(n, dict, path + String(i)));
  const literal = { bits: tag(ast[0]) + children.map(x => x.bits).join(''), refs: children.flatMap(x => x.refs) };
  const id = dict.findIndex(x => exact(x, ast));
  if (id < 0) return literal;
  const bits = tag('@') + fixed(id, widthFor(dict.length));
  return bits.length < literal.bits.length ? { bits, refs: [{ path, id }] } : literal;
}

export function pack(corpus, dict = []) {
  dict.forEach(raw);
  corpus.forEach(raw);
  const dictionary = fixed(dict.length, 8) + dict.map(raw).join('');
  const count = fixed(corpus.length, 8);
  const covered = corpus.map(x => cover(x, dict));
  const bits = dictionary + count + covered.map(x => x.bits).join('');
  const padding = (8 - bits.length % 8) % 8;
  const padded = bits + '0'.repeat(padding);
  const bytes = Buffer.from(padded.match(/.{8}/g).map(b => parseInt(b, 2)));
  return {
    bits, hex: bytes.toString('hex'), padding, bitLength: bits.length,
    totalBytes: bytes.length, dictionaryBytes: Math.ceil(dictionary.length / 8),
    references: covered.map(c => c.refs)
  };
}

export function unpack(hex, padding) {
  if (typeof hex !== 'string' || !/^(?:[\da-f]{2})+$/.test(hex) ||
      !Number.isInteger(padding) || padding < 0 || padding > 7) throw new Error('invalid stream');
  const all = [...Buffer.from(hex, 'hex')].map(b => fixed(b, 8)).join('');
  if (padding && all.slice(-padding).includes('1')) throw new Error('invalid padding');
  const bits = all.slice(0, all.length - padding);
  let pos = 0;
  const take = n => {
    if (pos + n > bits.length) throw new Error('truncated stream');
    const s = bits.slice(pos, pos += n);
    return s.length ? parseInt(s, 2) : 0;
  };
  const dict = [];
  const decode = refs => {
    const op = tags[take(3)];
    if (op === '@') {
      if (!refs || !dict.length) throw new Error('illegal dictionary reference');
      const id = take(widthFor(dict.length));
      if (id >= dict.length) throw new Error('unknown dictionary reference');
      return structuredClone(dict[id]);
    }
    if (!Object.hasOwn(spec, op)) throw new Error('invalid opcode');
    return [op, ...Array.from({ length: spec[op] }, () => decode(refs))];
  };
  const entries = take(8);
  for (let i = 0; i < entries; i++) dict.push(decode(false));
  const count = take(8);
  const corpus = Array.from({ length: count }, () => decode(true));
  if (pos !== bits.length) throw new Error('trailing data');
  return { dict, corpus };
}

export function select(corpus, candidates, { maxEntries, maxDictionaryBytes, exactEntries = false } = {}) {
  if (!Number.isInteger(maxEntries) || maxEntries < 0 ||
      !Number.isInteger(maxDictionaryBytes) || maxDictionaryBytes < 1 ||
      !Array.isArray(candidates) || candidates.length > 8) throw new RangeError('invalid selection bounds');
  const uniq = new Map(candidates.map(x => [raw(x), x]));
  const pool = [...uniq.keys()].sort().map(k => uniq.get(k));
  let best = null;
  let subsets = 0;
  for (let mask = 0; mask < 2 ** pool.length; mask++) {
    const dict = pool.filter((_, i) => mask & (1 << i));
    if (dict.length > maxEntries || (exactEntries && dict.length !== maxEntries)) continue;
    const data = pack(corpus, dict);
    subsets++;
    if (data.dictionaryBytes > maxDictionaryBytes) continue;
    if (!best || data.bitLength < best.data.bitLength ||
        (data.bitLength === best.data.bitLength && dict.length < best.dict.length))
      best = { dict, data };
  }
  if (!best) throw new Error('no feasible dictionary');
  const decoded = unpack(best.data.hex, best.data.padding);
  if (!exact(decoded.corpus, corpus) || !exact(decoded.dict, best.dict)) throw new Error('round trip failed');
  return { ...best, subsets };
}
