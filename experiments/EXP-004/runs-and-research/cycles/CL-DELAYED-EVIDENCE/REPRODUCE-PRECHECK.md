# Reproduce the small precheck

```sh
d=experiments/EXP-004/runs-and-research/cycles/CL-DELAYED-EVIDENCE
t=$(mktemp -d)
f=3b23d09f99eb17597217ef85bc167bef69664961
git worktree add --detach "$t/a" "$f"
git worktree add --detach "$t/b" "$f"
run() { (ulimit -v 524288; ulimit -f 2048; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 30s python "$@"); }
run "$t/a/$d/precheck.py" > "$t/primary.json"
run "$t/b/$d/precheck.py" > "$t/replay.json"
run "$t/b/$d/audit.py" "$t/primary.json" "$t/replay.json" > "$t/audit.json"
cmp "$t/audit.json" "$d/precheck-results/audit.json"
(cd "$d/precheck-results" && sha256sum -c SHA256SUMS)
```

Raw timing changes on replay. Only original archived data are expected to hit raw hashes. Linux W00 bwrap/seccomp runner and Python standard library required.
