from dataclasses import FrozenInstanceError
import json
import unittest

from tdsi_core.graph import CapabilityGraph, GraphError


class GraphTests(unittest.TestCase):
    def make_graph(self):
        graph = CapabilityGraph()
        graph.add("twice_then_inc", ("double", "inc"))
        graph.add("nested", ("abs", "twice_then_inc"))
        graph.add("alternative", ("neg", "square"))
        for name in graph:
            graph.set_status(name, "trusted")
        return graph

    def test_recursive_expansion_preserves_order_and_depth(self):
        graph = self.make_graph()
        self.assertEqual(graph.expand(("nested", "dec")),
                         ("abs", "double", "inc", "dec"))
        self.assertEqual(graph.get("nested").depth, 2)
        self.assertEqual(graph.dependencies("nested", transitive=True),
                         {"abs", "twice_then_inc", "double", "inc"})

    def test_invalidation_follows_transitive_dependencies_only(self):
        graph = self.make_graph()
        affected = graph.invalidate(["inc"], "primitive implementation changed")
        self.assertEqual(affected, {"twice_then_inc", "nested"})
        self.assertEqual(graph.get("nested").status, "suspended")
        self.assertEqual(graph.get("alternative").status, "trusted")
        self.assertEqual(graph.expand(("nested",)), ("abs", "double", "inc"))

    def test_node_invalidation_includes_self(self):
        graph = self.make_graph()
        self.assertEqual(graph.invalidate(["twice_then_inc"], "counterexample"),
                         {"twice_then_inc", "nested"})

    def test_definitions_cannot_be_silently_rewritten(self):
        graph = self.make_graph()
        with self.assertRaises(GraphError):
            graph.add("nested", ("square",))
        with self.assertRaises(FrozenInstanceError):
            graph.get("nested").program = ("inc",)
        with self.assertRaises(TypeError):
            graph.nodes["injected"] = graph.get("nested")

    def test_missing_dependencies_and_cycles_are_rejected(self):
        graph = CapabilityGraph()
        with self.assertRaises(GraphError):
            graph.add("a", ("missing",))
        with self.assertRaises(GraphError):
            graph.add("a", ("a",))
        graph.add("a", ("inc",))
        graph.add("b", ("a",))
        data = graph.to_dict()
        data["nodes"][0]["program"] = ["b"]
        with self.assertRaises(GraphError):
            CapabilityGraph.from_dict(data)

    def test_json_roundtrip_can_read_non_topological_order(self):
        graph = self.make_graph()
        data = json.loads(json.dumps(graph.to_dict()))
        data["nodes"].reverse()
        restored = CapabilityGraph.from_dict(data)
        self.assertEqual(restored.expand(("nested",)), graph.expand(("nested",)))
        self.assertEqual(restored.get("alternative").status, "trusted")
        self.assertEqual(restored.to_dict(), data)

    def test_roundtrip_preserves_insertion_order_across_dependency_depths(self):
        graph = CapabilityGraph()
        graph.add("first", ("inc",), metadata={"created": 1})
        graph.add("second", ("first", "double"), metadata={"created": 2})
        graph.add("third", ("second", "square"), metadata={"created": 3})
        graph.add("later_shallow", ("abs",), metadata={"created": 4})
        graph.set_status("second", "trusted")
        before = json.loads(json.dumps(graph.to_dict()))
        restored = CapabilityGraph.from_dict(before)
        self.assertEqual(restored.to_dict(), before)
        self.assertEqual(list(restored), ["first", "second", "third", "later_shallow"])
        self.assertEqual(restored.invalidate(["inc"], "changed"),
                         {"first", "second", "third"})
        self.assertEqual(restored.get("later_shallow").status, "candidate")

    def test_expansion_bound_and_invalid_status(self):
        graph = self.make_graph()
        with self.assertRaises(GraphError):
            graph.expand(("nested", "nested"), max_steps=5)
        with self.assertRaises(GraphError):
            graph.set_status("nested", "absolutely_true")

    def test_noop_macro_explosion_has_a_structural_bound(self):
        graph = CapabilityGraph()
        graph.add("empty", ())
        previous = "empty"
        for i in range(24):
            current = f"doubled_noop_{i}"
            graph.add(current, (previous, previous))
            previous = current
        with self.assertRaisesRegex(GraphError, "structural traversal"):
            graph.expand((previous,), max_steps=10)

    def test_deep_linear_graph_does_not_depend_on_python_recursion(self):
        graph = CapabilityGraph()
        previous = "inc"
        for i in range(1200):
            current = f"layer_{i}"
            graph.add(current, (previous,))
            previous = current
        self.assertEqual(graph.expand((previous,), max_steps=1), ("inc",))


if __name__ == "__main__":
    unittest.main()
