# Reproduce M02

Result branch path is the repository working directory; execution copies are detached at the exact preregistered runtime freeze (which includes data + traces generators, but no outputs).

```sh
p=experiments/EXP-004/runs-and-research/cycles/CL-SHARED-OBSERVATION
freeze=bc2ca49ec1191c54a80546de51b507bd641a4eb6
tmp=$(mktemp -d)
git worktree add --detach "$tmp/p" "$freeze"
git worktree add --detach "$tmp/q" "$freeze"
run() { (ulimit -v 524288; ulimit -f 4096; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 45s python "$@"); }
run "$tmp/p/$p/growth.py" > "$tmp/primary.json"
run "$tmp/q/$p/growth.py" > "$tmp/replay.json"
run "$p/recompute-growth.py" "$tmp/primary.json" "$tmp/replay.json" > "$tmp/audit.json"
cmp "$tmp/audit.json" "$p/growth-results/audit.json"
```

Recreate raw records of **the committed executions** and verify archived hashes (not repeated timing-dependent hashes):

```sh
mkdir "$tmp/archive"
for runid in primary replay; do
  cat "$p/growth-results/$runid.json.gz.b64.part"* | base64 -d | gzip -cd > "$tmp/archive/$runid.json"
done
cp "$p/growth-results/audit.json" "$tmp/archive/"
sum="$(readlink -f "$p/growth-results/SHA256SUMS")"
(cd "$tmp/archive" && sha256sum -c "$sum")
run "$p/recompute-growth.py" "$tmp/archive/primary.json" "$tmp/archive/replay.json"
```

Python standard library, W00 Linux bwrap/seccomp runtime, GNU gzip/coreutils. Runtime canary/isolation contract reuses W00's implemented Linux path; this cycle is not a new security audit. Raw runs include exact candidate submissions and independent target records after training. Opening those records is an unaudited exposure to the outcome, so do not reuse this cohort for a later blind test.
