# Reproduce the real stored lookup gate

```sh
d=experiments/EXP-004/runs-and-research/cycles/CL-LAU-WAKE
t=$(mktemp -d)
f=e26d30e6961f2c3b6b75a6ec5b524e6344a3acff
git worktree add --detach "$t/a" "$f"
git worktree add --detach "$t/b" "$f"
run() { (ulimit -v 524288; ulimit -f 2048; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 30s python "$@"); }
run "$t/a/$d/exercise.py" > "$t/primary.json"
run "$t/b/$d/exercise.py" > "$t/replay.json"
run "$t/b/$d/audit.py" "$t/primary.json" "$t/replay.json" > "$t/audit.json"
cmp "$t/audit.json" "$d/gate-results/audit.json"
(cd "$d/gate-results" && sha256sum -c SHA256SUMS)
```

Timed raw hashes vary across fresh runs. SQLite VM callback numbers compare only in the matching measured build; Linux outer limits and no runtime dependency besides stdlib. No terminal contract evaluated in this gate.
