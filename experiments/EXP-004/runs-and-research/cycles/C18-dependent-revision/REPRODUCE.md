# Reproduce C18

Use the immutable C17 archive and frozen C18 commit in [environment](results/environment.txt). Start in two clean detached copies, each writing separate outputs:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C18-dependent-revision
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 >run.json.gz
test ! -s run.stderr
test "$(wc -c <run.json.gz)" -lt 524288
gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Run `python "$p/audit.py" primary.json replay.json`. The originals also decompress from their tracked base64+gzip files. [Execution hashes](results/run-status.txt); reported timing varies, logical fields should agree.
