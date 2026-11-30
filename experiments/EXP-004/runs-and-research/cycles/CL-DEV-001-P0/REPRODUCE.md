# Reproduce CL-DEV-001 P0-A01

Use Linux and the existing W00 bubblewrap/seccomp runner. Build in a fresh detached worktree while keeping both actual raw records, rather than overwriting either.

```sh
p=experiments/EXP-004/runs-and-research/cycles/CL-DEV-001-P0
git worktree add --detach /tmp/cl0-reproduction 975842bcd46903ae8abdde456c149a332154b13e
(cd /tmp/cl0-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") > /tmp/cl0-reproduction.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/cl0-$id.json"; done
sha256sum /tmp/cl0-primary.json /tmp/cl0-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/cl0-primary.json /tmp/cl0-replay.json
python "$p/audit.py" /tmp/cl0-primary.json /tmp/cl0-reproduction.json
```

Recorded primary and detached replay used this controller each with stderr captured and 512 KiB maximum compressed output, 4 MiB maximum raw, checked gzip and base64 round trip. [Hashes and statuses](results/run-status.txt) and [actual tools and freeze/source hashes](results/environment.txt). Physical timing and peak values vary. Replay is not an independent scientific replication.
