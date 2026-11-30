# Reproduce C17

Start from the exact freeze in [environment](results/environment.txt), which includes the immutable original C16 raw archive. Use Linux, bubblewrap and libseccomp. Run in two clean detached trees, assigning separate output paths:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C17-derived-interface
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Run `python "$p/audit.py" primary.json replay.json`, or decode the two original base64+gzip records. Logic retained; physical measurements vary. [Original hashes](results/run-status.txt).
