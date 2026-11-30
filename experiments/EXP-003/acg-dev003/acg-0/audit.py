#!/usr/bin/env python3
"""ACG-0 archive audit: hash ledger, raw-trajectory recount, recursive-call identity.

Usage: python3 audit.py <run-dir> <frozen-src-dir> [--negative-control]
Writes audit-output.json next to this script and prints a summary.
Read-only with respect to the archived run directory.
"""
import gzip, hashlib, json, sys, os, collections

RUN = sys.argv[1]
SRC = sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audit-output.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
report = {}

# 1. file hashes
hashes = json.load(open(os.path.join(RUN, 'hashes.json')))
report['fileHashes'] = {f: {'expected': h, 'actual': sha(os.path.join(RUN, f)), 'ok': sha(os.path.join(RUN, f)) == h} for f, h in hashes.items()}
report['allFileHashesOk'] = all(v['ok'] for v in report['fileHashes'].values())
if '--negative-control' in sys.argv:
    # flip one byte of a copy of summary.json in memory; confirm verifier logic would reject
    bad = bytearray(open(os.path.join(RUN, 'summary.json'), 'rb').read()); bad[10] ^= 1
    report['negativeControl'] = {'tamperedSummaryHashDiffers': hashlib.sha256(bytes(bad)).hexdigest() != hashes['summary.json']}

# 2. source hashes
manifest = json.load(open(os.path.join(RUN, 'manifest.json')))
report['source'] = manifest['source']; report['sourceHashes'] = {f: {'expected': h, 'actual': sha(os.path.join(SRC, f)), 'ok': sha(os.path.join(SRC, f)) == h} for f, h in manifest['sourceHashes'].items()}
report['allSourceHashesOk'] = all(v['ok'] for v in report['sourceHashes'].values())

# 3. raw recount
runs = []; fixtures = {}
with gzip.open(os.path.join(RUN, 'original.jsonl.gz'), 'rt') as fh:
    for line in fh:
        x = json.loads(line)
        if 'fixture' in x: fixtures[x['fixture']['seed']] = x['fixture']['data']
        else: runs.append(x['run'])
report['runs'] = len(runs); report['fixtures'] = len(fixtures)
keys = collections.Counter((r['seed'], r['arm'], r['cap'], r['fixed']) for r in runs)
report['duplicateRunKeys'] = sum(1 for v in keys.values() if v > 1)
ledger_ok = all(r['used'] == sum(r['counts'].values()) and r['used'] <= r['cap'] and r['left'] == r['cap'] - r['used'] for r in runs)
report['ledgerAtomicity'] = ledger_ok
probes = sum(len(cp[n]) for r in runs for cp in r['checkpoints'] for n in ('development', 'held', 'retained'))
report['probes'] = probes
report['checkpoints'] = sum(len(r['checkpoints']) for r in runs)
report['paths'] = sum(len(t['paths']) for r in runs for t in r['traces'])
report['rejectedRecorded'] = sum(len(t['rejected']) for r in runs for t in r['traces'])
report['acceptedEntries'] = sum(len(r['library']) for r in runs)
report['recursiveEntries'] = sum(1 for r in runs for s in r['library'] if s['parents'])
# parent-before-child and stage ordering
order_ok = True
for r in runs:
    for i, s in enumerate(r['library']):
        for p in s['parents']:
            if not any(l['id'] == p and l['stage'] < s['stage'] for l in r['library'][:i]): order_ok = False
report['parentOrderingOk'] = order_ok
# recursive calls in probe plans
events = []
for r in runs:
    rec = {s['id'] for s in r['library'] if s['parents']}
    for cp in r['checkpoints']:
        for n in ('development', 'held', 'retained'):
            for p in cp[n]:
                called = [t[0] for t in (p['plan'] or []) if t[0] in rec]
                if called: events.append({'seed': r['seed'], 'arm': r['arm'], 'cap': r['cap'], 'fixed': r['fixed'], 'label': cp['label'], 'set': n, 'id': p['id'], 'kind': p['kind'], 'called': called, 'pass': p['pass']})
report['recursiveProbeEvents'] = events
report['recursiveProbeEventCount'] = len(events)
report['recursiveProbeEventsPassed'] = sum(1 for e in events if e['pass'])
report['recursiveCallsBySet'] = dict(collections.Counter(e['set'] for e in events))
# recursive formed per (arm,cap)
formed = collections.Counter()
for r in runs:
    if any(s['parents'] for s in r['library']): formed[(r['arm'], r['cap'], r['fixed'])] += 1
report['runsWithRecursive'] = {f'{a}/{c}/{"fixed" if f else "full"}': n for (a, c, f), n in sorted(formed.items())}
# equal coverage sets A/260k vs R1/720k
lookup = {(r['seed'], r['arm'], r['cap'], r['fixed']): r for r in runs}
def final_set(r): return [p['id'] for p in r['checkpoints'][-1]['held'] if p['pass']]
report['equalCoverageSets'] = sum(1 for seed in manifest['config']['seeds'] if final_set(lookup[(seed, 'A', 260000, False)]) == final_set(lookup[(seed, 'R1', 720000, False)]))
report['A260kMeanTraining'] = sum(lookup[(s, 'A', 260000, False)]['used'] for s in manifest['config']['seeds']) / 12
report['R1_720kMeanTraining'] = sum(lookup[(s, 'R1', 720000, False)]['used'] for s in manifest['config']['seeds']) / 12
# per seed identical sets detail
report['perSeedEqualSets'] = {str(s): final_set(lookup[(s, 'A', 260000, False)]) == final_set(lookup[(s, 'R1', 720000, False)]) for s in manifest['config']['seeds']}
# stops, failures
report['stops'] = dict(collections.Counter(r['stop'] for r in runs))
report['failures'] = json.load(open(os.path.join(RUN, 'failures.json')))
report['inductionBudgetAborts'] = sum(1 for r in runs for c in r['candidates'] if c.get('status') == 'induction_budget_no_commit')
# compare with archived audit
arch = json.load(open(os.path.join(RUN, '..', '..', 'audit-archive.json')))
report['vsArchivedAudit'] = {k: {'archived': arch[k], 'recount': report[k]} for k in ('runs', 'paths', 'probes', 'rejected', 'accepted', 'recursive', 'equalCoverageSets', 'inducedBudgetStops') if k in report}
report['vsArchivedAudit']['rejected'] = {'archived': arch['rejected'], 'recount': report['rejectedRecorded']}
report['vsArchivedAudit']['accepted'] = {'archived': arch['accepted'], 'recount': report['acceptedEntries']}
report['vsArchivedAudit']['recursive'] = {'archived': arch['recursive'], 'recount': report['recursiveEntries']}
report['vsArchivedAuditOk'] = all(v['archived'] == v['recount'] for v in report['vsArchivedAudit'].values())
report['environment'] = {'python': sys.version.split()[0], 'node': manifest['node']}
json.dump(report, open(OUT, 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in report.items() if k not in ('fileHashes', 'sourceHashes', 'recursiveProbeEvents', 'perSeedEqualSets', 'runsWithRecursive')}, indent=1, ensure_ascii=False))
print('recursiveProbeEvents:', [(e['seed'], e['arm'], e['cap'], e['set'], e['pass']) for e in events])
