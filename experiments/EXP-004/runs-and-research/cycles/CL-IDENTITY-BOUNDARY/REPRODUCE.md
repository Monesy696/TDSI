# Reproduce I01

Use two worktrees of `e2aed53736ed62f9157e3a445a7771d69e7786af` including complete source history for the F01 learner. Set `p=experiments/EXP-004/runs-and-research/cycles/CL-IDENTITY-BOUNDARY`. With W00 isolation tooling installed, run `(ulimit -v 524288; ulimit -f 4096; LC_ALL=C PYTHONHASHSEED=0 timeout 45s python "$p/controller.py") > NAME.json` from each. Run `python "$p/audit.py" primary.json replay.json`. Embedded raw copies can also be expanded using `base64 -d "$p/results/NAME.json.gz.b64" | gzip -dc > NAME.json`; check the named SHA in `results/run-status.txt`.
