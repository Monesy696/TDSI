"""Run against a clean detached PR6 root with PR4 history fetched as refs/audit/pr4."""
from pathlib import Path
import gzip, hashlib, json, os, subprocess

def historical_hash(data):
    # Driver passes Buffer to canonical(x), not bytes to SHA directly. Buffer
    # has enumerable index keys; canonical sorts lexicographically.
    return hashlib.sha256(('{'+','.join(f'"{i}":{data[int(i)]}' for i in sorted(map(str, range(len(data)))))+'}').encode()).hexdigest()

root = Path('experiments/EXP-003/ra-dev001')
for mf in sorted(root.glob('*/runs/*/manifest.json')):
    d = mf.parent
    m = json.loads(mf.read_text())
    src = m['source']
    match = historical = 0
    problems = []
    for k, expected in m['hashes'].items():
        p = Path(os.path.normpath(d.parent.parent / k))
        if p.is_file() and historical_hash(p.read_bytes()) == expected:
            match += 1
            continue
        blob = subprocess.run(['git', 'show', f'{src}:{p.as_posix()}'], capture_output=True)
        if blob.returncode == 0 and historical_hash(blob.stdout) == expected:
            historical += 1
        else:
            problems.append(k)
    assert subprocess.run(['git', 'merge-base', '--is-ancestor', src, 'HEAD']).returncode == 0
    (raw,) = d.glob('*-raw.json.gz')
    body = gzip.decompress(raw.read_bytes())
    rows = json.loads(body)
    print(d.name, 'source', src, 'head_match', match, 'historical_match', historical,
          'problems', problems, 'rows', len(rows), 'raw_sha256', hashlib.sha256(body).hexdigest())
p = 'experiments/EXP-003/m1-dev002/runs/run-46246335371-1/original.jsonl.gz'
b = subprocess.check_output(['git', 'show', f'refs/audit/pr4:{p}'])
print('PR4 original', hashlib.sha256(b).hexdigest(), len(gzip.decompress(b).splitlines()))
