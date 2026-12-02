# Reproduce the Click event family

Use two detached worktrees at frozen execution commit `b22f8ff2f38f811c15e0abfb41c0d04bf1081cfb`. Obtain the authentic input repository, backed by a full graph including `934813e4d421071a1b3db3973c02fe2721359a6e`; shallow clones are rejected. Input graph and policy hashes are checked by the runtime. The independent audit uses the archived graph rather than native Git outcomes.

```sh
d=experiments/EXP-004/runs-and-research/cycles/CL-DELAYED-EVIDENCE
t=$(mktemp -d)
f=b22f8ff2f38f811c15e0abfb41c0d04bf1081cfb
git clone --branch 8.1.8 --single-branch https://github.com/pallets/click.git "$t/click"
git worktree add --detach "$t/a" "$f"
git worktree add --detach "$t/b" "$f"
run() { (ulimit -v 524288; ulimit -f 4096; export PYTHONHASHSEED=0 LC_ALL=C PYTHONDONTWRITEBYTECODE=1; timeout 45s python "$@"); }
run "$t/a/$d/d2_lab.py" "$t/click" > "$t/primary.json"
run "$t/b/$d/d2_lab.py" "$t/click" > "$t/replay.json"
run "$d/d2_audit.py" "$t/primary.json" "$t/replay.json" > "$t/audit.json"
cmp "$t/audit.json" "$d/d2-results/audit.json"
```

For recorded raw checksums concatenate named split streams, base64 decode, and gzip decompress. The original (timed) raw JSON differs from clean reruns by design. Native terminals run only after all teaching; stop if the raw frozen checkpoints or independent scores disagree. Scope: separate real semantic family under matched arrival tapes, no E5 or interpretation as a randomized population.
