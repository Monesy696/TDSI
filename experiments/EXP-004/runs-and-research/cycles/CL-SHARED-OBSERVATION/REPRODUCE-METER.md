# M01 reproduction

From the repository root, create a detached second worktree at freeze `fff20995595d6e8b8fb292ca658315c73e57d3f1`, and run the frozen scripts twice from distinct checkouts. This reproduces the finite control, not an enrollment or a capability experiment.

```sh
p=experiments/EXP-004/runs-and-research/cycles/CL-SHARED-OBSERVATION
freeze=fff20995595d6e8b8fb292ca658315c73e57d3f1
t=$(mktemp -d)
git worktree add --detach "$t/a" "$freeze"
git worktree add --detach "$t/b" "$freeze"
run() { (ulimit -v 524288; ulimit -f 2048; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 15s python "$@"); }
run "$t/a/$p/exercise.py" > "$t/primary.json"
run "$t/b/$p/exercise.py" > "$t/replay.json"
run "$t/b/$p/audit.py" "$t/primary.json" "$t/replay.json"
(cd "$p/results" && sha256sum -c SHA256SUMS)
```

Timestamps, thread scheduling and timings are not expected to match raw hashes on new runs. The archive hashes correspond to the committed recordings. The displayed filesystem resource limit applies per file, not whole checkout. No nonstandard packages required.
