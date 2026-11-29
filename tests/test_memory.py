import json
from pathlib import Path
import tempfile
import unittest

from tdsi_core.graph import CapabilityGraph
from tdsi_core.memory import CheckpointError, load_checkpoint, save_checkpoint
from tdsi_core.trust import BetaTrust


class MemoryTests(unittest.TestCase):
    def test_checkpoint_retains_graph_and_thinking_frontier(self):
        graph = CapabilityGraph()
        graph.add("candidate", ("inc", "double"))
        trust = BetaTrust()
        trust.observe("fresh-test", False)
        state = {"graph": graph.to_dict(), "trust": trust.to_dict(),
                 "pending": [{"goal": "继续验证", "missing": "new counterexample"}],
                 "budget_left": 123, "rng_state": [1, 2, 3]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "checkpoint.json"
            digest = save_checkpoint(path, state)
            self.assertEqual(len(digest), 64)
            restored = load_checkpoint(path)
            self.assertEqual(restored, state)
            self.assertEqual(CapabilityGraph.from_dict(restored["graph"]).expand(("candidate",)),
                             ("inc", "double"))
            self.assertEqual(BetaTrust.from_dict(restored["trust"]).failures, 1)

    def test_corruption_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoint.json"
            save_checkpoint(path, {"result": 17})
            payload = json.loads(path.read_text())
            payload["state"]["result"] = 18
            path.write_text(json.dumps(payload))
            with self.assertRaisesRegex(CheckpointError, "digest"):
                load_checkpoint(path)

    def test_failed_serialization_preserves_previous_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoint.json"
            save_checkpoint(path, {"result": "valid"})
            with self.assertRaises(CheckpointError):
                save_checkpoint(path, {"result": float("nan")})
            self.assertEqual(load_checkpoint(path), {"result": "valid"})
            self.assertEqual([p.name for p in Path(directory).iterdir()], ["checkpoint.json"])

    def test_unsupported_schema_and_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoint.json"
            save_checkpoint(path, {})
            payload = json.loads(path.read_text())
            payload["schema_version"] = 2
            path.write_text(json.dumps(payload))
            with self.assertRaisesRegex(CheckpointError, "schema"):
                load_checkpoint(path)
            path.write_text('{"format":"tdsi-core-checkpoint","format":"other"}')
            with self.assertRaisesRegex(CheckpointError, "duplicate"):
                load_checkpoint(path)


if __name__ == "__main__":
    unittest.main()
