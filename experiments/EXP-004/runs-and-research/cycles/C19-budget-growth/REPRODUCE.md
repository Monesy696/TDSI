# Reproduce C19

Use immutable C17 evidence and C19 frozen source from [environment](results/environment.txt). On Linux with bubblewrap and libseccomp, run in two clean detached trees using distinct output paths:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C19-budget-growth
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Use `python "$p/audit.py" primary.json replay.json`. Or decompress tracked original base64+gzip records. Logical fields match, physical timings vary. [Original hashes](results/run-status.txt).
