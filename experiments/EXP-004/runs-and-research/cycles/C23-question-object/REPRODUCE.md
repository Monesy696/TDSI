# Reproduce C23-A01

Requires Linux W00 isolated fixture, Python, Git and shell tools. The complete C21 record is present in the frozen history.

```sh
p=experiments/EXP-004/runs-and-research/cycles/C23-question-object
git worktree add --detach /tmp/c23-reproduction 692968ecdb8a8f64ed72cf35d9592ed620a55ddd
(cd /tmp/c23-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") >/tmp/c23-new.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/c23-$id.json"; done
sha256sum /tmp/c23-primary.json /tmp/c23-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/c23-primary.json /tmp/c23-replay.json
python "$p/audit.py" /tmp/c23-primary.json /tmp/c23-new.json
```

[Digests and exit statuses](results/run-status.txt). Only physical measurements may change on a valid replay. Do not interpret the replay as additional samples.
