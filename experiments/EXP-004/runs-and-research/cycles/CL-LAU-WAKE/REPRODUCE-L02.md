# L02 external relation and held-record ablation

```sh
d=experiments/EXP-004/runs-and-research/cycles/CL-LAU-WAKE
f=c607f57391daf391c1b3f4353315c95034127a83
t=$(mktemp -d)
git worktree add --detach "$t/a" "$f"
git worktree add --detach "$t/b" "$f"
run() { (ulimit -v 524288; ulimit -f 4096; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 45s python "$@"); }
run "$t/a/$d/l02_lab.py" > "$t/primary.json"
run "$t/b/$d/l02_lab.py" > "$t/replay.json"
run "$d/l02_audit.py" "$t/primary.json" "$t/replay.json" > "$t/audit.json"
cmp "$t/audit.json" "$d/l02-results/audit.json"
```

Linux W00 bwrap/seccomp, stdlib-only host. Source data pinned in C24; no remote data required. For verification of original archives base64 decode each .xz.b64 stream and decompress with xz -dc, and run `sha256sum -c` against committed `SHA256SUMS`. Original run timing and corresponding raw hashes are machine-dependent. JSON set summaries are canonical list length and SHA-256; actual lists can be reproduced from frozen code via the isolated worker.
