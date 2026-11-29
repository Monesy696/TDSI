import unittest

from tdsi_core.dsl import Budget, BudgetExceeded, ExecutionError, execute


class ExpandedGraph:
    def expand(self, program):
        expanded = []
        for token in program:
            expanded.extend(("inc", "double") if token == "macro" else (token,))
        return tuple(expanded)


class DSLTests(unittest.TestCase):
    def test_composition_is_ordered(self):
        self.assertEqual(execute(("inc", "double"), 3), 8)
        self.assertEqual(execute(("double", "inc"), 3), 7)

    def test_macro_is_not_free_computation(self):
        budget = Budget(2)
        self.assertEqual(execute(("macro",), 3, ExpandedGraph(), budget=budget), 8)
        self.assertEqual(budget.spent, 2)
        with self.assertRaises(BudgetExceeded):
            execute(("inc",), 0, budget=budget)
        self.assertEqual(budget.spent, 2)

    def test_budget_rejects_without_overspending(self):
        budget = Budget(3)
        budget.charge(2)
        with self.assertRaises(BudgetExceeded):
            budget.charge(2)
        self.assertEqual((budget.spent, budget.remaining), (2, 1))
        for bad in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                budget.charge(bad)

    def test_domain_overflow_is_charged_and_rejected(self):
        budget = Budget(4)
        with self.assertRaises(ExecutionError):
            execute(("square",), 1001, budget=budget)
        self.assertEqual(budget.spent, 1)
        with self.assertRaises(ExecutionError):
            execute((), 1_000_001)

    def test_no_python_eval_or_implicit_type_conversion(self):
        for program in [("__import__('os')",), "inc", (4,)]:
            with self.assertRaises(ExecutionError):
                execute(program, 1)
        for value in (True, 1.0, "1"):
            with self.assertRaises(ExecutionError):
                execute(("inc",), value)

    def test_primitive_shift_and_identity(self):
        self.assertEqual(execute(("inc",), 5, inc_step=2), 7)
        self.assertEqual(execute(("inc", "dec"), 5, inc_step=2), 6)
        self.assertEqual(execute((), -7), -7)


if __name__ == "__main__":
    unittest.main()
