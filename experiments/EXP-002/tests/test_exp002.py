import json
import sys
import unittest
from pathlib import Path
from itertools import product

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from exp002 import oracle, tasks
from exp002.engine import Agent, ARMS, Exhausted, Meter, Node, execute

class TestExp002(unittest.TestCase):
    def test_two_evaluators_exhaustively_agree(self):
        for kind, primitives in tasks.PRIMITIVES.items():
            for length in (1, 2, 3):
                for program in product(primitives, repeat=length):
                    for drift in (False, True):
                        for x in oracle.domain(kind):
                            self.assertEqual(execute(program, x, kind, drift, Meter(100, 100)), oracle.canonical(program, x, kind, drift))
    def test_noncommutative_and_drift(self):
        self.assertEqual(oracle.canonical(("add", "mul"), 3, "scalar"), 8)
        self.assertEqual(oracle.canonical(("mul", "add"), 3, "scalar"), 7)
        self.assertEqual(oracle.canonical(("add",), 3, "scalar", True), 5)
        self.assertEqual(oracle.canonical(("reverse",), (2, 7), "pair"), (7, 2))
    def test_mutated_candidate_is_rejected(self):
        inputs = oracle.domain("scalar")
        outputs = tuple(oracle.canonical(("add", "mul"), x, "scalar") for x in inputs)
        self.assertFalse(oracle.exact(("mul", "add"), inputs, outputs, "scalar")[0])
        self.assertFalse(oracle.exact(None, inputs, outputs, "scalar")[0])
        self.assertFalse(oracle.exact(("add",), inputs, (), "scalar")[0])
    def test_dependency_gate_ablation_has_observable_effect(self):
        for arm, expected in (("dynamic", False), ("dynamic_no_gate", True)):
            a = Agent(arm)
            a.nodes["n000"] = Node("n000", "scalar", ("add",), ("add",), ((0, 8),), (), {"add": 0}, authorized=False)
            a.nodes["n001"] = Node("n001", "scalar", ("n000",), ("add",), ((0, 1),), ("n000",), {"add": 0})
            self.assertEqual("n001" in a.prepare("scalar", False), expected)
    def test_invalidation_budget_failure_does_not_advance_epoch(self):
        a = Agent("cache", per_task=1)
        a.nodes["n000"] = Node("n000", "scalar", ("add",), ("add",), ((0, 1),), (), {"add": 0})
        with self.assertRaises(Exhausted):
            a.prepare("scalar", True)
        self.assertEqual(a.epoch, 0)
        self.assertTrue(a.nodes["n000"].authorized)
    def test_meter_cumulative_and_task_caps(self):
        m = Meter(7, 4)
        m.charge("a", 4)
        with self.assertRaises(Exhausted):
            m.charge("b")
        m.begin()
        m.charge("c", 3)
        with self.assertRaises(Exhausted):
            m.charge("d")
        self.assertEqual(m.used, 7)
        with self.assertRaises(ValueError):
            m.charge("bad", -1)
    def test_json_resume_preserves_next_task(self):
        a = Agent("dynamic")
        train = ((0, 2), (1, 4), (2, 6))
        val = ((3, 8), (4, 10), (5, 1), (6, 3))
        a.solve("scalar", train, val)
        b = Agent.restore(json.loads(json.dumps(a.state())))
        self.assertEqual(a.solve("scalar", train, val), b.solve("scalar", train, val))
        self.assertEqual(a.state(), b.state())
    def test_probe_no_mutation(self):
        a = Agent("cache")
        original = json.dumps(a.state(), sort_keys=True)
        b = Agent.restore(a.state(), probe_budget=5000)
        b.solve("scalar", ((0, 1),), ((1, 2),), learn=False)
        self.assertEqual(original, json.dumps(a.state(), sort_keys=True))
        self.assertFalse(b.nodes)
    def test_expanded_depth_same_for_all_arms(self):
        for arm in ARMS:
            a = Agent(arm, max_depth=5)
            self.assertIsNone(a.flatten(("add",) * 6))
            self.assertEqual(len(a.flatten(("add",) * 5)), 5)
    def test_type_separation(self):
        a = Agent("cache")
        symbols = a.prepare("pair", False)
        self.assertTrue(all(p not in symbols for p in tasks.PRIMITIVES["scalar"]))
    def test_full_semantic_development_split(self):
        discovery, transfer = tasks.catalog()
        self.assertFalse({v["id"] for v in discovery} & {v["id"] for v in transfer})
        self.assertTrue(all(v["depth"] >= 4 for v in transfer))
        for task in discovery + transfer:
            train, validation = tasks.examples(task, 3000)
            self.assertFalse({x for x,y in train} & {x for x,y in validation})

if __name__ == "__main__":
    unittest.main()
