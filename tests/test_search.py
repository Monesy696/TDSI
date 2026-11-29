import unittest

from tdsi_core.dsl import Budget, execute
from tdsi_core.graph import CapabilityGraph
from tdsi_core.search import synthesize


class SearchTests(unittest.TestCase):
    def test_finds_program_and_generalizes_to_disjoint_inputs(self):
        budget = Budget(5000)
        result = synthesize([(-3, -5), (0, 1), (4, 9)], None, budget)
        self.assertIsNotNone(result.program)
        for x in (-17, 23):
            self.assertEqual(execute(result.program, x), 2 * x + 1)
        self.assertEqual(result.work_units, budget.spent)

    def test_finite_examples_do_not_certify_a_general_rule(self):
        # With this insufficient evidence, identity is indistinguishable from
        # square. The independent held-out validator, not search, must reject it.
        result = synthesize([(0, 0), (1, 1)], None, Budget(100))
        self.assertEqual(result.program, ())
        self.assertNotEqual(execute(result.program, 3), 9)

    def test_budget_exhaustion_and_no_budget_leak(self):
        budget = Budget(2)
        result = synthesize([(3, 100)], None, budget)
        self.assertTrue(result.exhausted)
        self.assertIsNone(result.program)
        self.assertEqual(budget.spent, 2)
        self.assertLessEqual(result.candidates, 2)

    def test_macro_can_extend_reachable_programs_without_hiding_cost(self):
        graph = CapabilityGraph()
        graph.add("triple_inc", ("inc", "inc", "inc"))
        graph.set_status("triple_inc", "trusted")
        examples = [(-3, 0), (2, 5)]
        without = synthesize(examples, graph, Budget(100), max_calls=1,
                             allowed_macros=[])
        budget = Budget(100)
        with_macro = synthesize(examples, graph, budget, max_calls=1)
        self.assertIsNone(without.program)
        self.assertEqual(with_macro.program, ("triple_inc",))
        self.assertEqual(with_macro.expanded_length, 3)
        self.assertGreaterEqual(budget.spent, 6)

    def test_untrusted_and_suspended_macros_are_not_silently_used(self):
        graph = CapabilityGraph()
        graph.add("triple_inc", ("inc", "inc", "inc"))
        examples = [(-3, 0), (2, 5)]
        self.assertIsNone(synthesize(examples, graph, Budget(100), max_calls=1).program)
        explored = synthesize(examples, graph, Budget(100), max_calls=1,
                              allowed_macros=["triple_inc"])
        self.assertEqual(explored.program, ("triple_inc",))
        graph.set_status("triple_inc", "suspended")
        blocked = synthesize(examples, graph, Budget(100), max_calls=1,
                             allowed_macros=["triple_inc"])
        self.assertIsNone(blocked.program)

    def test_deterministic_and_expansion_limit(self):
        graph = CapabilityGraph()
        graph.add("triple_inc", ("inc", "inc", "inc"))
        graph.set_status("triple_inc", "trusted")
        examples = [(-3, 0), (2, 5)]
        results = [synthesize(examples, graph, Budget(100), max_calls=1,
                              max_expanded=2) for _ in range(2)]
        self.assertEqual(results[0], results[1])
        self.assertIsNone(results[0].program)

    def test_renaming_identical_archives_preserves_search_order_and_cost(self):
        # Context hashes reverse the lexical order of IDs in these archives.
        # Finite-budget behavior must depend on capability structure, not names.
        first, second = CapabilityGraph(), CapabilityGraph()
        for graph, target, distractor in (
            (first, "a_target_scope_1", "z_distractor_scope_1"),
            (second, "z_target_scope_2", "a_distractor_scope_2"),
        ):
            graph.add(target, ("inc", "inc", "inc"))
            graph.add(distractor, ("dec", "dec", "dec"))
            graph.set_status(target, "trusted")
            graph.set_status(distractor, "trusted")
        examples = [(-3, 0), (2, 5)]
        for explicit in (False, True):
            with self.subTest(explicit_allowlist=explicit):
                results = [
                    synthesize(examples, graph, Budget(100), max_calls=1,
                               allowed_macros=list(reversed(graph.nodes)) if explicit else None)
                    for graph in (first, second)
                ]
                self.assertIsNotNone(results[0].program)
                self.assertIsNotNone(results[1].program)
                self.assertEqual(first.expand(results[0].program),
                                 second.expand(results[1].program))
                self.assertEqual(results[0].candidates, results[1].candidates)
                self.assertEqual(results[0].work_units, results[1].work_units)

    def test_invalid_evidence_and_unknown_macro_are_rejected(self):
        for examples in ([], [(True, 2)], [(1,)], [(1, 1_000_001)]):
            with self.assertRaises(ValueError):
                synthesize(examples, None, Budget(100))
        with self.assertRaises(ValueError):
            synthesize([(1, 2)], None, Budget(100), allowed_macros=["unknown"])


if __name__ == "__main__":
    unittest.main()
