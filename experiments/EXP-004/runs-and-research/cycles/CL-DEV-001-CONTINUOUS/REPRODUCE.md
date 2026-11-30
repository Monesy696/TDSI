# CL-DEV-001-CONTINUOUS A01 reproduction

Requires the W00 Linux fixture and the exact branch history preserving the P0 inputs. No outside data, GPU, or paid service required.

```sh
p=experiments/EXP-004/runs-and-research/cycles/CL-DEV-001-CONTINUOUS
git worktree add --detach /tmp/cl1-reproduction c6da84ea7c353f88b079f58befe9d8ec79afa16c
(cd /tmp/cl1-reproduction; LC_ALL=C PYTHONHASHSEED=0 timeout 65s python "$p/controller.py") >/tmp/cl1-reproduction.json
for id in primary replay; do base64 -d "$p/results/$id.json.gz.b64" | gzip -d >"/tmp/cl1-$id.json"; done
sha256sum /tmp/cl1-primary.json /tmp/cl1-replay.json "$p/results/audit.json"
python "$p/audit.py" /tmp/cl1-primary.json /tmp/cl1-replay.json
python "$p/audit.py" /tmp/cl1-primary.json /tmp/cl1-reproduction.json
```

Original and detached archives had zero stderr and process exit, with 512 KiB compressed and 4 MiB raw ceilings. [Environment](results/environment.txt), [actual run and hashes](results/run-status.txt). Physical measures vary. Cross-check all statements from the fixed raw report when reading any later summary.
