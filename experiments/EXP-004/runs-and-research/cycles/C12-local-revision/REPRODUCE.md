# Reproduce C12

Linux with the inherited W00 gate, bubblewrap, libseccomp, Python, timeout and gzip. Exact measured versions and frozen source hashes are in [results/environment.txt](results/environment.txt). From repository root, check out the frozen execution SHA in each of two clean detached trees and run the following command in each, with a separate absolute output path for each tree:

```bash
set -euo pipefail
p=experiments/EXP-004/runs-and-research/cycles/C12-local-revision
LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py" 2>run.stderr |
  gzip -n | head -c 524288 > run.json.gz
test ! -s run.stderr &&
  test "$(wc -c <run.json.gz)" -lt 524288 && gzip -t run.json.gz
gzip -dc run.json.gz | head -c 4194304 >run.json
test "$(wc -c <run.json)" -lt 4194304
```

Use the corrected `audit.py` from this result revision, not the frozen original auditor documenting the assertion failure. The frozen evaluator in both learning invocations is unchanged. For the original stored records, decode each `primary.json.gz.b64` or `replay.json.gz.b64` with `base64 -d | gzip -dc`. Run `python "$p/audit.py" primary.json replay.json`. Compare full logical traces; CPU/wall/RSS and compressed byte counts can vary. [CYCLE-REPORT.md](CYCLE-REPORT.md) separates update accuracy from retained positives and from capability growth.
