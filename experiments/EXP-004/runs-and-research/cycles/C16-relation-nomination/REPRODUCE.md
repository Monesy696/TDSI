# Reproduce C16

Use a Linux environment with Python, bubblewrap and libseccomp. See [environment](results/environment.txt) and [A02 correction](REGISTRATION-A02.md). From two clean detached A02 trees with separate output files:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C16-relation-nomination
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Use the corrected result commit audit, not the stale-constant A02 audit: `python "$p/audit.py" primary.json replay.json`. The original two successful logs can be obtained via base64 decode and gzip decompression; [SHA256](results/run-status.txt), logical totals reproduce, physical timings vary.
