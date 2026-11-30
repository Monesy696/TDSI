# C21-A01 reproduction

On a Linux installation with the W00 isolated runtime and repository history:

```sh
p=experiments/EXP-004/runs-and-research/cycles/C21-typed-relations
git worktree add --detach /tmp/c21-reproduction 486d5fe3fad3eb75d376e64e383c40186d247ef3
(cd /tmp/c21-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") > /tmp/c21-reproduction.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/c21-$id.json"; done
sha256sum /tmp/c21-primary.json /tmp/c21-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/c21-primary.json /tmp/c21-replay.json
python "$p/audit.py" /tmp/c21-primary.json /tmp/c21-reproduction.json
```

See [real run statuses](results/run-status.txt) and [runtime](results/environment.txt). Physical measurements vary; verdicts, snapshots and operation counts should match.
