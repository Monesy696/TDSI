# Reproduce C24

Use the W00 Linux fixture, Python, Git and shell tools. The freeze includes the already reduced music dataset; rerun doesn't need Internet. To check full source provenance separately, use exactly the upstream Git commit given in the registration. The full upstream database is not included or passed into the learner.

```sh
p=experiments/EXP-004/runs-and-research/cycles/C24-catalog-transfer
git worktree add --detach /tmp/c24-reproduction 5802a42d0d0f0e5028d0db961f0f31642c779cd4
(cd /tmp/c24-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") >/tmp/c24-reproduction.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/c24-$id.json"; done
sha256sum /tmp/c24-primary.json /tmp/c24-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/c24-primary.json /tmp/c24-replay.json
python "$p/audit.py" /tmp/c24-primary.json /tmp/c24-reproduction.json
# Optional, only if the exact upstream SQLite file was obtained:
python "$p/verify_source.py" /path/to/Chinook_Sqlite.sqlite
```

Canonical JSON digest and counts should match; base64/gzip container bytes may change if recompressed with another zlib version. SQLite opcode progress counts depend on the SQLite version, so use the [recorded versions](results/environment.txt) when requiring exact machine equality.
