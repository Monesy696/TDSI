"""Extract a static relation only: no source package is imported or run."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import sysconfig

PACKAGES=("asyncio","email","importlib")

def pick(root, package):
    names={}
    for path in sorted((root/package).rglob("*.py")):
        parts=path.relative_to(root).with_suffix("").parts
        mod=".".join(parts[:-1] if parts[-1]=="__init__" else parts)
        assert mod not in names
        names[mod]=path
    return names

def one(root,package):
    paths=pick(root,package)
    edges=set()
    files={}
    for module,f in paths.items():
        raw=f.read_bytes()
        files[str(f.relative_to(root))]=hashlib.sha256(raw).hexdigest()
        for a in ast.walk(ast.parse(raw)):
            if isinstance(a,ast.Import):
                resolved=[item.name for item in a.names]
            elif isinstance(a,ast.ImportFrom):
                name=a.module or ""
                if a.level:
                    scope=module if f.name=="__init__.py" else module.rpartition(".")[0]
                    name=importlib.util.resolve_name("."*a.level+name,scope)
                resolved=[name,*[name+"."+item.name for item in a.names]]
            else:
                continue
            edges.update((module,m) for m in resolved if m in paths and m!=module)
    return dict(nodes=sorted(paths),edges=sorted(edges),source_files=files)

def encode(data): return json.dumps(data,indent=2,sort_keys=True)+"\n"

def main():
    root=Path(sysconfig.get_path("stdlib")) if len(sys.argv)<2 else Path(sys.argv[1])
    print(encode(dict(python=sys.version.split()[0],packages={p:one(root,p) for p in PACKAGES})),end="")

if __name__=="__main__":
    main()
