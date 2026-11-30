"""Input-only provenance check; never visit official evaluation or access outputs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

EXPECTED = "399030444e0ab0cc8b4e199870fb20b863846f34"
EXCLUDE = {"00d62c1b", "5521c0d9"}


def canonical(grid):
    base = tuple(tuple(row) for row in grid)
    candidates=[]
    for _ in range(4):
        for a in (base,tuple(tuple(reversed(row)) for row in base)):
            m={}
            renamed=tuple(tuple(m.setdefault(x,len(m)) for x in row) for row in a)
            candidates.append(renamed)
        base = tuple(zip(*base[::-1]))
    return min(candidates)


def main(root):
    revision=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    assert revision==EXPECTED
    tr=root/"data"/"training"
    files=sorted(tr.glob("*.json"))
    assert len(files)==400
    tasks={}
    for f in files:
        ob=json.loads(f.read_text())
        # Canonical multiset of all accessible input grids only; no output fields.
        tasks[f.stem]=tuple(sorted(canonical(pair["input"])
                            for part in ("train","test") for pair in ob[part]))
    banned={tasks[k] for k in EXCLUDE}
    groups={}
    for k,sig in tasks.items():
        if sig not in banned:
            groups.setdefault(sig,[]).append(k)
    cohort=[i for i in tasks if tasks[i] in banned]
    ge2=[sorted(a) for a in groups.values() if len(a)>1]
    frozen_ids='\n'.join(sorted(i for a in groups.values() for i in a)).encode()
    print(json.dumps(dict(commit=revision,train_files=len(tasks),quarantine=sorted(cohort),
         exact_canonical_input_groups=len(groups),nonunique_groups=sorted(ge2),
         eligible_ids_sha256=hashlib.sha256(frozen_ids).hexdigest(),
         official_evaluation_accessed=False,model_runs=0),indent=2,sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]))
