# Reproduce C15

Use Linux, Python, bubblewrap and libseccomp. Provision two detached trees at the exact freeze in [environment.txt](results/environment.txt), writing outputs to distinct paths:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C15-capacity-admission
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Or obtain the saved original and replay JSON by decoding each base64 archive through gzip. Run `python "$p/audit.py" primary.json replay.json`. Logic and admission bytes should match; physical resources vary. [Original hashes](results/run-status.txt).
