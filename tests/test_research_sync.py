"""Integration tests against disposable local Git remotes, never GitHub."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("research_sync", ROOT / "tools/research_sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class ResearchSyncTests(unittest.TestCase):
    def git(self, root, *args):
        return subprocess.run(["git", "-C", str(root), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.remote, self.repo, self.other = base / "remote.git", base / "a", base / "b"
        subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(self.remote)], check=True, capture_output=True)
        self.repo.mkdir()
        self.git(self.repo, "init", "--initial-branch=main")
        for name in sync.REQUIRED:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("research baseline\n")
        self.git(self.repo, "add", ".")
        self.commit(self.repo, "Initial checkpoint")
        self.git(self.repo, "remote", "add", "origin", str(self.remote))
        self.git(self.repo, "push", "-u", "origin", "main")
        subprocess.run(["git", "clone", str(self.remote), str(self.other)], check=True, capture_output=True)

    def commit(self, repo, message):
        self.git(repo, "-c", "user.name=Sync Test", "-c", "user.email=sync@example.invalid", "commit", "-m", message)

    def advance_remote(self):
        (self.other / "CURRENT_STATE.md").write_text("another research session\n")
        self.git(self.other, "add", ".")
        self.commit(self.other, "Advance research")
        self.git(self.other, "push", "origin", "main")

    def test_same_revision_and_document_changes_are_reported(self):
        state, code = sync.run("start", self.repo)
        self.assertEqual(code, 0)
        self.assertTrue(state["freshness_verified"])
        (self.repo / "THEORY.md").write_text("local hypothesis refinement\n")
        checked, code = sync.run("check", self.repo)
        self.assertEqual(code, 0)
        self.assertEqual(checked["changed_documents"], ["THEORY.md"])

    def test_remote_advance_blocks_stale_session(self):
        sync.run("start", self.repo)
        self.advance_remote()
        with self.assertRaises(sync.SyncError):
            sync.run("check", self.repo)

    def test_old_checkout_cannot_start_as_latest(self):
        self.advance_remote()
        with self.assertRaises(sync.SyncError):
            sync.run("start", self.repo)

    def test_new_head_requires_rereading(self):
        sync.run("start", self.repo)
        (self.repo / "IDEA_HISTORY.md").write_text("new committed history\n")
        self.git(self.repo, "add", ".")
        self.commit(self.repo, "Change the local checkpoint")
        with self.assertRaisesRegex(sync.SyncError, "head"):
            sync.run("check", self.repo)

    def test_branch_switch_requires_new_session(self):
        sync.run("start", self.repo)
        self.git(self.repo, "switch", "-c", "another-session")
        with self.assertRaisesRegex(sync.SyncError, "branch"):
            sync.run("check", self.repo)

    def test_offline_cannot_certify_freshness(self):
        state, code = sync.run("start", self.repo, offline=True)
        self.assertFalse(state["freshness_verified"])
        self.assertEqual(code, 2)
        with self.assertRaises(sync.SyncError):
            sync.run("check", self.repo)

    def test_fetch_failure_does_not_use_cached_revision(self):
        sync.run("start", self.repo)
        self.git(self.repo, "remote", "set-url", "origin", str(self.remote / "missing"))
        with self.assertRaises(sync.SyncError):
            sync.run("check", self.repo)

    def test_missing_required_file_is_rejected(self):
        (self.repo / "OPEN_QUESTIONS.md").unlink()
        with self.assertRaisesRegex(sync.SyncError, "OPEN_QUESTIONS"):
            sync.run("start", self.repo)

    def test_check_without_start_is_rejected(self):
        with self.assertRaisesRegex(sync.SyncError, "No session"):
            sync.run("check", self.repo)


if __name__ == "__main__":
    unittest.main()
