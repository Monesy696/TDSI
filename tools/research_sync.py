#!/usr/bin/env python3
"""Verify a Git research checkpoint; never commits, pushes, or merges."""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REQUIRED = (
    "CURRENT_STATE.md", "THEORY.md", "IDEA_HISTORY.md", "OPEN_QUESTIONS.md",
    "theory/DECISIONS.md", "core/results/pilot/REPORT.md", "experiments/RESULTS.md",
)


class SyncError(Exception):
    pass


def git(root, *args):
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                                text=True, encoding="utf-8", timeout=45)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SyncError(f"Git command could not complete: {type(exc).__name__}") from exc
    if result.returncode:
        # Do not print remote URLs or transport errors that could include credentials.
        raise SyncError(f"Git {' '.join(args[:2])} failed (exit {result.returncode}); freshness is unverified.")
    return result.stdout.strip()


def snapshot(root, offline=False):
    root = Path(git(root, "rev-parse", "--show-toplevel"))
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    if missing:
        raise SyncError("Missing required research files: " + ", ".join(missing))
    fresh = not offline
    if fresh:
        git(root, "fetch", "--no-tags", "origin", "main")
    head = git(root, "rev-parse", "HEAD")
    branch = git(root, "symbolic-ref", "--short", "HEAD")
    remote = git(root, "rev-parse", "refs/remotes/origin/main")
    if fresh:
        git(root, "merge-base", "--is-ancestor", remote, head)
    return root, {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "branch": branch, "head": head, "origin_main": remote,
        "freshness_verified": fresh,
        "working_tree": git(root, "status", "--porcelain=v1"),
        "documents": {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in REQUIRED},
    }


def session_path(root):
    path = Path(git(root, "rev-parse", "--git-path", "tdsi-session.json"))
    return path if path.is_absolute() else root / path


def run(command, root, offline=False):
    root, current = snapshot(root, offline)
    path = session_path(root)
    if command == "start":
        path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        current["next"] = "Read the required files and linked reports. Re-run check before committing."
        return current, 0 if current["freshness_verified"] else 2
    if not path.is_file():
        raise SyncError("No session baseline. Run start, then read the required research files.")
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise SyncError("Invalid session baseline. Run start and read the research files again.") from exc
    if not current["freshness_verified"] or not baseline.get("freshness_verified"):
        raise SyncError("Offline or unverified session. Run online start and re-read before claiming synchronization.")
    for key in ("head", "branch", "origin_main"):
        if baseline.get(key) != current[key]:
            raise SyncError(f"Research revision changed ({key}). Reconcile changes, run start and re-read; do not overwrite or force-push.")
    current["changed_documents"] = [name for name in REQUIRED if baseline.get("documents", {}).get(name) != current["documents"][name]]
    current["next"] = "Review the working tree; commit and push or open a PR. A successful check does not publish files or sync chats."
    return current, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "check"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--offline", action="store_true", help="diagnostics only; exits 2 and cannot certify freshness")
    args = parser.parse_args()
    try:
        result, code = run(args.command, args.repo, args.offline)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    except SyncError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
