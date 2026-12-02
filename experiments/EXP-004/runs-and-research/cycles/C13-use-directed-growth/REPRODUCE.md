# Reproduce C13

Use Linux, bubblewrap and libseccomp as in W00. Pinned source and environment versions are in [results/environment.txt](results/environment.txt). In two separate clean detached trees at the frozen SHA, run this from each root using fresh output file names:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C13-use-directed-growth
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Or decode the archived `primary.json.gz.b64` and `replay.json.gz.b64` via `base64 -d | gzip -dc`. Run `python "$p/audit.py" primary.json replay.json`. Logical and IPC fields agree; wall, RSS and complete byte hashes can differ across reruns. [Original checksums](results/run-status.txt).
