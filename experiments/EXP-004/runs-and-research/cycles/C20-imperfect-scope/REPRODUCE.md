# Reproduce C20-A01

Requires the documented W00 bubblewrap/seccomp runtime, Python, Git, POSIX shell, gzip. From a clone including execution branch history:

```sh
p=experiments/EXP-004/runs-and-research/cycles/C20-imperfect-scope
git worktree add --detach /tmp/c20-reproduction 851a17444d27f0f8b81e9a9e09828d9196f3bf5a
(cd /tmp/c20-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") >/tmp/c20-reproduction.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/c20-$id.json"; done
sha256sum /tmp/c20-primary.json /tmp/c20-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/c20-primary.json /tmp/c20-replay.json
python "$p/audit.py" /tmp/c20-primary.json /tmp/c20-reproduction.json
```

See [actual verification digests](results/run-status.txt) and [tools](results/environment.txt). Output is deterministic outside runtime fields. The rerun is correlated by design and does not add independent sample size.
