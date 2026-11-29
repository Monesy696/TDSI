"""Verify the desktop snapshot against its independent bundle and raw data."""
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import zipfile

archive, bundle, out = map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
def sha(data):
    return hashlib.sha256(data).hexdigest()
assert sha(archive.read_bytes())=="b4a5c5bacd796208df21a84815042cef94f5e6e4d727767a9b9857a72f89485a"
assert sha(bundle.read_bytes())=="c8452d016af189c7caf19437f4e9f13cb8389d3854ad3e227fd38fbc02dabf90"
repo=out/"desktop"
subprocess.run(["git","clone","--no-checkout",str(bundle.resolve()),str(repo)],check=True)
def git(*args):
    return subprocess.check_output(["git","-C",str(repo),*args])
git("bundle","verify",str(bundle.resolve()))
git("fsck","--full")
head=git("rev-parse","HEAD").decode().strip()
assert head=="8189278403ecbeb9808650277258156d161db031"
path="results/EXP-001-2026-11-29/"
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert z.read("TDSI-Core-v0.1.0.bundle")==bundle.read_bytes()
    metadata=json.loads(z.read("PACKAGE_METADATA.json"))
    tracked=git("ls-tree","-r","--name-only","-z",head).decode().strip("\0").split("\0")
    assert set(tracked)==set(metadata["source_and_data_sha256"])
    for name in tracked:
        raw=z.read("TDSI-Core/"+name)
        assert sha(raw)==metadata["source_and_data_sha256"][name], name
        assert raw==git("show",head+":"+name), name
    manifest=json.loads(z.read("TDSI-Core/"+path+"manifest.json"))
    frozen=manifest["git_commit"]
    assert sha(z.read("TDSI-Core/"+path+"config.json"))==manifest["config_sha256"]
    for name,digest in manifest["source_sha256"].items():
        assert sha(git("show",f"{frozen}:tdsi_core/{name}"))==digest, name
    rows=list(csv.DictReader(z.read("TDSI-Core/"+path+"rounds.csv").decode().splitlines()))
    assert len(rows)==5120
    keys={(r["seed"],r["group"],r["round"]) for r in rows}
    assert len(keys)==5120
    counts={}
    for r in rows:
        key=r["seed"],r["round"]
        counts.setdefault(key,set()).add(r["task_id"])
    assert len(counts)==1280 and all(len(s)==1 for s in counts.values())
    metrics={}
    all_checkpoints=[]
    for group in ("search","skill","confidence","tdsi"):
        summaries=[]
        for seed in range(20):
            stem=f"TDSI-Core/{path}{group}_seed_{seed:03}"
            run=json.loads(z.read(stem+".json"))
            chk=json.loads(z.read(stem+".checkpoint.json"))
            all_checkpoints.append(chk)
            sm=run["summary"]
            armrows=[r for r in rows if r["seed"]==str(seed) and r["group"]==group]
            assert len(armrows)==sm["tasks"]==64 and sm["complete"]
            assert sum(int(r["success"]) for r in armrows)/64==sm["task_success"]
            assert sum(int(r[k]) for r in armrows for k in ("search_work","calibration_work","management_work"))==sm["learning_work"]
            assert sm["total_work"]==sm["learning_work"]+sm["evaluation_work"]
            summaries.append(sm)
        metrics[group]={k:statistics.mean(s[k] for s in summaries) for k in
                        ("task_success","learning_work","evaluation_work","total_work","calibration_work","final_transfer_coverage")}
    assert len(all_checkpoints)==80
for label,revision in (("frozen",frozen),("release",head)):
    git("checkout","--detach",revision)
    result=subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests","-v"],cwd=repo,capture_output=True,text=True)
    (out/(label+"-tests.txt")).write_text(result.stdout+result.stderr)
    print(result.stderr[-300:])
    result.check_returncode()
print(json.dumps(dict(tracked=len(tracked),head=head,frozen=frozen,rows=len(rows),checkpoints=len(all_checkpoints),metrics=metrics),sort_keys=True))
