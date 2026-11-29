#!/usr/bin/env python3
"""Check local references, research-map integrity, and reproducible visuals."""
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    errors, links = [], 0
    data = json.loads((ROOT / "docs/research-map.json").read_text())
    nodes = {n["id"]: n for n in data["nodes"]}
    if len(nodes) != len(data["nodes"]):
        errors.append("Duplicate research-map node ID")
    groups = {g["id"] for g in data["groups"]}
    for n in data["nodes"]:
        if n["group"] not in groups or n["status"] not in {"idea", "hypothesis", "partial", "implemented", "evidence"}:
            errors.append(f"Invalid group or status: {n['id']}")
        for key in ("source", "question"):
            if not (ROOT / "docs" / urlsplit(n[key]).path).resolve().is_file():
                errors.append(f"Missing map source: {n['id']} {n[key]}")
    for a, b, label in data["edges"]:
        if a not in nodes or b not in nodes or not label:
            errors.append(f"Invalid map relation: {a} -> {b}")
    for path in ROOT.rglob("*.md"):
        if ".git" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        # Code samples are not document links.
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        targets = re.findall(r"\]\(([^\s)]+)\)", text) + re.findall(r'(?:href|src)="([^"]+)"', text)
        for target in targets:
            parsed = urlsplit(target)
            if parsed.scheme or target.startswith(("#", "//")):
                continue
            local = (path.parent / unquote(parsed.path)).resolve()
            if not local.exists():
                errors.append(f"Broken local link in {path.relative_to(ROOT)}: {target}")
            links += 1
    generated = [ROOT / "docs/index.html", *[ROOT / "docs/assets" / name for name in ("hero.svg", "theory-panorama.svg", "idea-evolution.svg", "pilot-evidence.svg")]]
    before = {path: path.read_bytes() if path.exists() else None for path in generated}
    subprocess.run([sys.executable, str(ROOT / "tools/build_research_atlas.py")], check=True)
    for path, original in before.items():
        if original != path.read_bytes():
            errors.append(f"Generated file was stale: {path.relative_to(ROOT)}; regenerate and commit it")
    for path in generated[1:]:
        ET.parse(path)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"OK: {len(nodes)} concepts, {len(data['edges'])} relations, {links} local references, 5 reproducible generated artifacts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
