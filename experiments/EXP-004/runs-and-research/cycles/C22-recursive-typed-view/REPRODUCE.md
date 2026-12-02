# Reproduce C22-A01

Use the W00 bubblewrap/seccomp fixture on Linux, isolated /usr/bin/python3, Git including the archived C21 result, and shell tools. The measured learner and controller are at the freeze. The analysis correction is on the result commit.

```sh
p=experiments/EXP-004/runs-and-research/cycles/C22-recursive-typed-view
git worktree add --detach /tmp/c22-reproduction b1ecf7cdecc98df6e8c77895b93dccca11d99de4
(cd /tmp/c22-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") >/tmp/c22-reproduction.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/c22-$id.json"; done
sha256sum /tmp/c22-primary.json /tmp/c22-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/c22-primary.json /tmp/c22-replay.json
python "$p/audit.py" /tmp/c22-primary.json /tmp/c22-reproduction.json
```

[Recorded freeze environment](results/environment.txt), [run statuses](results/run-status.txt), and [original analysis failure](results/A01-audit.stderr.txt). The measured trajectory and resource observations are unchanged by the corrected audit.
