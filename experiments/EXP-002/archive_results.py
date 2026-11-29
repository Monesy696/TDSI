#!/usr/bin/env python3
"""Restore exact CI artifact bytes; never recompute or edit experimental values."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--repository", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    root = args.repository.resolve()
    name = "development-46232219637-1"
    candidates = [p.parent for p in args.artifact_root.rglob("run-manifest.json") if p.parent.name == name]
    if len(candidates) != 1:
        raise RuntimeError("Expected exactly one original development artifact")
    original = candidates[0].resolve()
    destination = root / "experiments/EXP-002/results" / name
    manifest = json.loads((original / "run-manifest.json").read_text())
    expected_source = "837c7c454c0f2ed619864fcf43c021bf081d540b"
    if manifest["source_commit"] != expected_source:
        raise RuntimeError("Artifact source differs from recorded execution")
    files = sorted(p for p in original.rglob("*") if p.is_file())
    if len(files) != 262:
        raise RuntimeError("Original artifact file count mismatch")
    # Check the actual artifact against all eight execution-time reproduction hashes.
    reproduction = json.loads((original / "public-reproduction.json").read_text())
    for record in reproduction["comparisons"]:
        path = original / "public-pilot" / record["file"]
        if digest(path) != record["sha256"]:
            raise RuntimeError("Original artifact digest mismatch: " + record["file"])
        if path.read_bytes() != (root / "core/results/pilot" / record["file"]).read_bytes():
            raise RuntimeError("Original artifact is not byte-identical to public pilot")
    corrections, hashes = [], []
    for path in files:
        rel = path.relative_to(original)
        current = destination / rel
        if not current.is_file():
            raise RuntimeError("Missing committed result: " + str(rel))
        raw, stored = path.read_bytes(), current.read_bytes()
        if raw != stored:
            if path.suffix != ".csv" or raw.replace(b"\r\n", b"\n") != stored.replace(b"\r\n", b"\n"):
                raise RuntimeError("Non-newline archival difference: " + str(rel))
            corrections.append({"path": rel.as_posix(), "previous_sha256": digest(current), "original_sha256": digest(path)})
        hashes.append({"path": rel.as_posix(), "bytes": len(raw), "sha256": digest(path)})
    # Validate every file before modifying anything.
    for path in files:
        rel = path.relative_to(original)
        if path.read_bytes() != (destination / rel).read_bytes():
            shutil.copyfile(path, destination / rel)
    analysis = root / "experiments/EXP-002/analysis"
    analysis.mkdir(exist_ok=True)
    proof = {
        "status": "verified_original_artifact_restored", "source_commit": expected_source,
        "original_data_commit_retained": "b5d21c01964b7aa1a6b61d373ec588c58e2d8246",
        "workflow_run_id": 46232219637, "artifact_id": 15298960085,
        "artifact_archive_digest_from_github": "sha256:5eb549c2a1e259a3abc5cbf390920f913d6084ef9dbb7c8dcaaf4f55205baf8e",
        "verified_files": len(files), "corrected_csv_line_endings": corrections,
        "public_reproduction_eight_files_byte_identical": True,
        "experiment_reexecuted": False, "values_changed": False,
    }
    (analysis / "archival.json").write_text(json.dumps(proof, indent=2) + "\n")
    (analysis / "archive-file-hashes.json").write_text(json.dumps(hashes, indent=2) + "\n")
    print(json.dumps(proof, sort_keys=True))

if __name__ == "__main__":
    main()
