"""Compare read-only original and independently run RA output directories, from PR6 clone root."""
from collections import Counter
from pathlib import Path
import gzip
import json
import sys

root = Path('experiments/EXP-003/ra-dev001')
for module, run in [('01-relations', 'ra1-pilot-v4'), ('02-value', 'ra2-dev'),
                    ('03-query', 'ra3-dev'), ('01-relations', 'ra1-dev')]:
    path = f'{run[:3]}-raw.json.gz'
    orig = root / module / 'runs' / run / path
    fresh = Path(f'audit-run-{run}') / path
    if not fresh.exists() and run not in sys.argv:
        print(run, 'output unavailable')
        continue
    a, b = [json.loads(gzip.decompress(p.read_bytes())) for p in (orig, fresh)]
    differences = Counter(k for u, v in zip(a, b) for k in u.keys() | v.keys()
                          if k not in u or k not in v or u[k] != v[k])
    physical_differences = Counter(
        k for u, v in zip(a, b)
        for x, y in [(u.get('physical') or {}, v.get('physical') or {})]
        for k in (x.keys() | y.keys()) if k not in x or k not in y or x[k] != y[k])
    print(run, len(a), len(b), dict(differences), 'physical fields', dict(physical_differences))
    assert not (physical_differences.keys() - {'wallMs', 'userCpuMs', 'sysCpuMs', 'peakRssKB'})
    assert len(a) == len(b) and not (differences.keys() - {'physical'})
