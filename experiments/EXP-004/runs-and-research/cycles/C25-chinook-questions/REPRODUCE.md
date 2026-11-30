# C25 reproduction

Use Linux with W00 isolation, recorded Python/SQLite versions, and Git history including C24.

```sh
p=experiments/EXP-004/runs-and-research/cycles/C25-chinook-questions
git worktree add --detach /tmp/c25-reproduction 188cf7f00444eb89bc0c2e6d1ff7889b920f3e3b
(cd /tmp/c25-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") >/tmp/c25-reproduction.json
for id in primary replay audit; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/c25-$id.json"; done
sha256sum /tmp/c25-primary.json /tmp/c25-replay.json /tmp/c25-audit.json
python "$p/audit.py" /tmp/c25-primary.json /tmp/c25-replay.json
python "$p/audit.py" /tmp/c25-primary.json /tmp/c25-reproduction.json
```
