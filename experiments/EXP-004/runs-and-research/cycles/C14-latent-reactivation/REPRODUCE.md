# Reproduce C14

On Linux with Python, bubblewrap and libseccomp, run in two clean detached trees at the freeze in [environment.txt](results/environment.txt), using separate output files:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C14-latent-reactivation
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Decode the archived originals with `base64 -d | gzip -dc` or verify the new runs with `python "$p/audit.py" primary.json replay.json`. Logical fields should agree; resource totals and full counts of compressed bytes need not. [Original hashes](results/run-status.txt).
