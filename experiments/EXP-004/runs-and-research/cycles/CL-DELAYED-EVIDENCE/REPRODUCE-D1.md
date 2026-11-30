# D1-R1 reproduction

Simulation source (not output archive): `dab873dcd043d548d1a782a08f6fd728379a4cd6`. Worktree paths are outside the repository. Linux W00 sandbox and Python standard library.

```sh
d=experiments/EXP-004/runs-and-research/cycles/CL-DELAYED-EVIDENCE
t=$(mktemp -d)
f=dab873dcd043d548d1a782a08f6fd728379a4cd6
git worktree add --detach "$t/a" "$f"
git worktree add --detach "$t/b" "$f"
run() { (ulimit -v 524288; ulimit -f 4096; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 45s python "$@"); }
run "$t/a/$d/necessity_regression.py" > "$t/regression.json"
run "$t/a/$d/main_lab.py" > "$t/primary.json"
run "$t/b/$d/main_lab.py" > "$t/replay.json"
run "$t/b/$d/recompute_D1.py" "$t/primary.json" "$t/replay.json" "$(dirname "$d")/CL-SHARED-OBSERVATION" > "$t/audit.json"
cmp "$t/audit.json" "$d/d1-r1-results/audit.json"
cmp "$t/regression.json" "$d/d1-r1-results/regression.json"
```

For original record integrity only: join each named split stream, decode base64 and decompress gzip; in a clean directory with both reconstructed JSON plus the archived audit and regression, run `sha256sum -c` against the committed `SHA256SUMS`. Execution time and raw SHA hashes of new runs are not expected to match.
