// RA-0 item 5: verify previous round (ACG-DEV-003, PR #5) against fixed originals.
//  - commit identity: PR#5 head local == origin/research/exp003-acg-dev003
//  - every manifest code hash recomputed (at PR#5 head; fallback: manifest source commit,
//    because lib/worlds.mjs was extended AFTER the ACG-4 run — recorded, not hidden)
//  - frozen original.jsonl.gz SHA-256
//  - frozen lib tests re-run
//  - representative rerun: ACG-3 routing from a scratch copy of the fixed source,
//    full deterministic comparison of summary + raw rows vs committed originals
// Run: node 00-audit/verify-prev.mjs   (writes 00-audit/verify-prev-output.json)
import { execFileSync, spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync, readdirSync, statSync, mkdirSync, cpSync, rmSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { join, dirname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const CH = '/home/user/Doubao/chats/38456024244874498';
const REPO = join(CH, 'TDSI');
const PR5 = join(CH, 'TDSI-ref-pr5');
const FROZEN = join(CH, 'TDSI-frozen-m1dev002');
const ACG = 'experiments/EXP-003/acg-dev003';
const PR5HEAD = '660410f4058653f8a385721524a5c64497a79559';
const sha = b => createHash('sha256').update(b).digest('hex');
const git = (args, cwd = REPO) => execFileSync('git', args, { cwd, encoding: 'utf8' }).trim();
const out = { checks: [], rerun: null };
function check(name, ok, detail) { out.checks.push({ name, ok, detail }); console.log(`${ok ? 'OK ' : 'BAD'} ${name}${detail ? ' — ' + detail : ''}`); }

// 1. commit identity
{
  const local = git(['rev-parse', 'research/exp003-acg-dev003']);
  const remote = git(['rev-parse', 'origin/research/exp003-acg-dev003']);
  const wt = git(['rev-parse', 'HEAD'], PR5);
  check('PR5 head identity', local === PR5HEAD && remote === PR5HEAD && wt === PR5HEAD, `${local.slice(0, 7)} local/remote/worktree`);
  const fr = git(['rev-parse', 'HEAD'], FROZEN);
  check('frozen worktree identity', fr.startsWith('12ff1157'), fr.slice(0, 7));
}

// 2. manifest hash verification
function* manifests(dir) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) yield* manifests(p);
    else if (e.name === 'manifest.json') yield p;
  }
}
const hashResults = [];
for (const mf of manifests(join(PR5, ACG))) {
  const m = JSON.parse(readFileSync(mf, 'utf8'));
  const modDir = dirname(dirname(dirname(mf))); // module dir (runs/<name>/manifest.json)
  const dicts = [];
  if (m.hashes) dicts.push(['hashes', m.hashes, modDir]);
  if (m.frozenSourceHashes) dicts.push(['frozenSourceHashes', m.frozenSourceHashes, join(modDir, 'frozen-src')]);
  if (m.libHashes) dicts.push(['libHashes', m.libHashes, join(PR5, ACG, 'lib')]);
  for (const [kind, dict, base] of dicts) {
    for (const [rel, expect] of Object.entries(dict)) {
      const abs = join(base, rel);
      let got = null, via = 'pr5-head';
      try { got = sha(readFileSync(abs)); } catch { via = 'missing-file'; }
      if (got !== expect && m.source) {
        // fallback: file content at the manifest's source commit (pre-extension versions)
        const repoRel = relative(PR5, abs).split('\\').join('/');
        try { const blob = execFileSync('git', ['show', `${m.source}:${repoRel}`], { cwd: PR5, maxBuffer: 64 * 1024 * 1024 }); const h = sha(blob); if (h === expect) { got = h; via = 'source-commit ' + m.source.slice(0, 7); } } catch { /* not found */ }
      }
      hashResults.push({ manifest: relative(join(PR5, ACG), mf), kind, file: rel, expect: expect.slice(0, 12), match: got === expect, via });
    }
  }
}
const badHashes = hashResults.filter(h => !h.match);
check('manifest code hashes', badHashes.length === 0, `${hashResults.length - badHashes.length}/${hashResults.length} match` + (badHashes.length ? ' BAD: ' + JSON.stringify(badHashes) : ''));
out.hashResults = hashResults;
// coverage note: acg-2/acg-3 runs carry no manifest.json (code identity rests on git commits
// + the ACG-3 representative rerun below); recorded as a scope limitation, not a failure.
out.manifestCoverage = { withManifest: ['acg-1', 'acg-4', 'acg-5'], withoutManifest: ['acg-2', 'acg-3'], note: 'acg-3 covered by representative rerun; acg-2 by commit identity only' };

// 3. archived original data hash (run-46246335371-1, archived by github-actions at 5c79ae92;
//    NOTE: the frozen worktree 12ff115 contains an EARLIER run dir with a different gzip byte
//    stream — the ACG-0 audit reference is the 5c79ae92 archive, verified here via git blob)
{
  const blob = execFileSync('git', ['show', '5c79ae92aaf2d61bf2420a8ed727c87413c59a02:experiments/EXP-003/m1-dev002/runs/run-46246335371-1/original.jsonl.gz'], { cwd: REPO, maxBuffer: 64 * 1024 * 1024 });
  const h = sha(blob);
  const bid = execFileSync('git', ['hash-object', '--stdin'], { cwd: REPO, input: blob, encoding: 'utf8' }).trim();
  check('archived original.jsonl.gz SHA-256 + blob', h === 'd392ee0580de467abb3e17f541c7d1af4a32e0a565f501126970c33b68a319ee' && bid === 'cec48d9739fa026dd44ff84907147a861af5e17a', `${h.slice(0, 16)} blob ${bid.slice(0, 12)}`);
}

// 4. frozen lib tests re-run — with diagnosis of the known stale assertion (finding F1)
{
  const r = spawnSync(process.execPath, ['lib/test.mjs'], { cwd: join(PR5, ACG), encoding: 'utf8' });
  const lines = (r.stdout || '').split('\n');
  const okLines = lines.filter(l => /^ok \d/.test(l)).map(l => l.trim());
  const badLines = lines.filter(l => /^not ok \d/.test(l)).map(l => l.trim());
  // diagnose: test 3 asserts OLD strings-world constants (size 40, P-cap at length 3).
  // The committed worlds.mjs is the ACG-5 extended 121-state world (cap 4). Verify the
  // semantic properties still hold so the failure is classified as stale-constant, not corruption.
  const diag = spawnSync(process.execPath, ['-e', `
import('./lib/worlds.mjs').then(({strings,table})=>{
const t=table(strings,[['X',0]]);
const ok = strings.domain.length===121
  && strings.step('ab',['X',0])==='b' && strings.step('',['X',0])===''
  && strings.step('abc',['P',0])==='abca' && strings.step('abc',['T',0])==='bca'
  && new Set(t).size<121
  && JSON.stringify(table(strings,[['T',0],['X',0]]))!==JSON.stringify(table(strings,[['X',0],['T',0]]));
console.log(ok?'DIAG_OK':'DIAG_BAD');
})`], { cwd: join(PR5, ACG), encoding: 'utf8' });
  const diagOk = (diag.stdout || '').includes('DIAG_OK');
  const staleOnly = okLines.length === 4 && badLines.length === 1 && badLines[0].includes('string world') && diagOk;
  check('frozen lib tests (F1: stale test-3 constants diagnosed)', staleOnly, `4/5 pass; failing: ${badLines[0] || 'none'}; extended-world semantics ${diagOk ? 'hold' : 'BROKEN'}`);
  out.findings = out.findings || [];
  out.findings.push({ id: 'F1', severity: 'low', where: 'PR#5 lib/test.mjs test 3', detail: 'asserts strings.domain.length===40 and step("abc",P)==="abc" (pre-extension world). Committed worlds.mjs is the 121-state cap-4 world used consistently by ACG-5 (manifest hashes match; independent rerun 0 diffs). Semantic properties (non-injective, non-commutative, step laws) verified to hold. Proposed constant fix shipped as proposed-pr5-test-fix.patch; PR#5 itself NOT modified.', tests: { ok: okLines, bad: badLines } });
}

// 5. representative rerun: ACG-3 routing from scratch copy of fixed source
{
  const scratch = join(CH, 'acg-dev003-scratch', 'ra0-rerun');
  rmSync(scratch, { recursive: true, force: true });
  mkdirSync(scratch, { recursive: true });
  cpSync(join(PR5, ACG), scratch, { recursive: true });
  const t0 = Date.now();
  const r = spawnSync(process.execPath, ['routing.mjs', '../acg-1/frozen-data/r1-720k-frozen.json', '../acg-1/frozen-data/other-arms-frozen.json', 'runs/acg3-routing'],
    { cwd: join(scratch, 'acg-3'), encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  const wallMs = Date.now() - t0;
  if (r.status !== 0) { check('ACG-3 representative rerun', false, r.stderr.slice(0, 400)); }
  else {
    const orig = JSON.parse(readFileSync(join(PR5, ACG, 'acg-3/runs/acg3-routing/routing-summary.json'), 'utf8'));
    const fresh = JSON.parse(readFileSync(join(scratch, 'acg-3/runs/acg3-routing/routing-summary.json'), 'utf8'));
    const { source: s1, ...o } = orig; const { source: s2, ...f } = fresh;
    const summaryEqual = JSON.stringify(o) === JSON.stringify(f);
    const rowsO = JSON.parse(gunzipSync(readFileSync(join(PR5, ACG, 'acg-3/runs/acg3-routing/routing-raw.json.gz'))).toString());
    const rowsF = JSON.parse(gunzipSync(readFileSync(join(scratch, 'acg-3/runs/acg3-routing/routing-raw.json.gz'))).toString());
    const rowsEqual = JSON.stringify(rowsO) === JSON.stringify(rowsF);
    check('ACG-3 rerun summary deterministic-equal', summaryEqual, `source orig=${s1.slice(0, 7)} rerun=${(s2 || 'none').slice(0, 7)}`);
    check('ACG-3 rerun raw rows deterministic-equal', rowsEqual, `${rowsO.length} vs ${rowsF.length} rows`);
    out.rerun = { wallMs, rows: rowsO.length, summaryEqual, rowsEqual, scratch };
  }
}

const allOk = out.checks.every(c => c.ok);
writeFileSync(join(here, 'verify-prev-output.json'), JSON.stringify({ ...out, allOk }, null, 1));
console.log(`\nverify-prev: ${out.checks.filter(c => c.ok).length}/${out.checks.length} checks ok`);
process.exit(allOk ? 0 : 1);