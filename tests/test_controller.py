"""Behavioral gates for the controller, not evidence for the TDSI hypothesis.

The harness creates integer pairs with an independent reference interpreter.
No Task object, reference program, or final test answers enter Controller.fit.
"""

from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tdsi_core.controller import Controller, GROUPS, PartialValidation
from tdsi_core.dsl import Budget, BudgetExceeded, ExecutionError, execute
from tdsi_core.memory import load_checkpoint, save_checkpoint
from tdsi_core.world import oracle


CONFIG = {
    "work_budget_per_task": 6000,
    "max_calls": 3,
    "max_expanded": 9,
    "credible_confidence": 0.95,
    "trust_threshold": 0.8,
    "audit_interval": 8,
    "max_macros": 24,
}
CALIBRATION_INPUTS = tuple(range(-12, -2)) + tuple(range(4, 14))


def examples(reference, inputs=(-3, -1, 0, 2)):
    return tuple((x, oracle(reference, x)) for x in inputs)


class Calibration:
    """A bounded callback exposing only calibration observations to a learner."""

    def __init__(self, pairs):
        self.pairs = tuple(pairs)
        self.calls = 0
        self.budgets = []
        self.inc_steps = []

    def __call__(self, program, graph, budget, inc_step):
        self.calls += 1
        self.budgets.append(budget)
        self.inc_steps.append(inc_step)
        evidence = []
        try:
            for x, expected in self.pairs:
                budget.charge(2)  # comparison and evidence bookkeeping
                try:
                    ok = execute(program, x, graph, inc_step, budget) == expected
                except ExecutionError:
                    ok = False
                evidence.append((x, expected, ok))
        except BudgetExceeded as exc:
            raise PartialValidation(evidence) from exc
        return evidence


def calibrator(reference):
    return Calibration(examples(reference, CALIBRATION_INPUTS))


def snapshot(controller):
    """Detach mutable fields; to_dict intentionally provides JSON state."""
    return json.dumps(controller.to_dict(), sort_keys=True)


class ControllerTests(unittest.TestCase):
    def controller(self, group="tdsi", **overrides):
        return Controller(group, CONFIG | overrides)

    def train(self, controller, task_id, reference, round_index=1):
        validation = calibrator(reference)
        result = controller.fit(task_id, examples(reference), validation, round_index)
        self.assertIsNotNone(result.program)
        self.assertFalse(result.exhausted)
        return result, validation

    def test_only_demonstrations_and_calibration_drive_candidate_repair(self):
        # A positive demonstration is also consistent with the wrong identity
        # program. Only the separately budgeted callback reveals counterexamples.
        controller = self.controller()
        validation = calibrator(("abs",))
        result = controller.fit("opaque-task-17", ((2, 2),), validation, 1)
        self.assertGreater(result.counterexamples, 0)
        self.assertGreaterEqual(validation.calls, 2)
        self.assertEqual(controller.graph.expand(result.program), ("abs",))
        self.assertTrue(all(b is validation.budgets[0] for b in validation.budgets))
        # These final answers are computed after fitting and are never fed back.
        for x in (-99, 99):
            self.assertEqual(execute(result.program, x, controller.graph), abs(x))

    def test_repeated_audit_does_not_recount_identical_evidence(self):
        controller = self.controller()
        self.train(controller, "task-inc", ("inc",))
        before = {key: value.to_dict() for key, value in controller.records.items()}
        result, validation = self.train(controller, "task-inc", ("inc",), 8)
        self.assertFalse(result.direct_reuse)
        self.assertEqual(validation.calls, 1)
        self.assertEqual({key: value.to_dict() for key, value in controller.records.items()},
                         before)
        self.assertTrue(all(record.count == 20 for record in controller.records.values()))

    def test_task_context_and_implementation_version_do_not_share_evidence(self):
        controller = self.controller()
        self.train(controller, "task-a", ("inc",))
        self.train(controller, "task-b", ("inc",), 2)
        self.assertEqual(len(controller.records), 2)
        old_records = {key: value.to_dict() for key, value in controller.records.items()}
        old_nodes = dict(controller.cache)
        controller.notify_change(2)
        repaired, validation = self.train(controller, "task-a", ("inc",), 3)
        self.assertFalse(repaired.direct_reuse)
        self.assertGreater(repaired.counterexamples, 0)
        self.assertTrue(all(step == 2 for step in validation.inc_steps))
        self.assertNotEqual(controller.cache["task-a"], old_nodes["task-a"])
        for key, evidence in old_records.items():
            self.assertEqual(controller.records[key].to_dict(), evidence)
        new_key = controller._key(controller.cache["task-a"], "task-a")
        self.assertNotIn(new_key, old_records)
        self.assertEqual(controller.records[new_key].count, 20)
        for x in (-50, 51):
            self.assertEqual(execute(repaired.program, x, controller.graph, inc_step=2), x + 1)

    def test_every_treatment_receives_the_same_change_notification(self):
        for group in GROUPS:
            with self.subTest(group=group):
                controller = self.controller(group)
                self.train(controller, "depends-inc", ("inc",))
                self.train(controller, "independent-abs", ("abs",), 2)
                outcome = controller.notify_change(2)
                self.assertEqual(controller.inc_step, 2)
                self.assertEqual(controller.environment_revision, 2)
                event = controller.events[-1]
                self.assertEqual(event["event"], "implementation_change")
                self.assertEqual(event["inc_step"], 2)
                self.assertGreater(outcome["management"], 0)
                expected = {"search": 0, "skill": 0, "confidence": 2, "tdsi": 1}[group]
                self.assertEqual(outcome["invalidated"], expected)
                if group == "tdsi":
                    self.assertEqual(controller.graph.get(controller.cache["depends-inc"]).status,
                                     "suspended")
                    self.assertEqual(controller.graph.get(controller.cache["independent-abs"]).status,
                                     "trusted")
                previous = snapshot(controller)
                self.assertEqual(controller.notify_change(2), {"management": 0, "invalidated": 0})
                self.assertEqual(snapshot(controller), previous)

    def test_prediction_is_read_only_for_cached_and_unseen_tasks(self):
        for group in GROUPS:
            with self.subTest(group=group):
                controller = self.controller(group)
                self.train(controller, "cached-inc", ("inc",))
                before = snapshot(controller)
                for task_id, reference in (("cached-inc", ("inc",)),
                                           ("new-abs", ("abs",))):
                    budget = Budget(1000)
                    program = controller.predict_program(task_id, examples(reference), budget)
                    self.assertIsNotNone(program)
                    self.assertGreater(budget.spent, 0)
                self.assertEqual(snapshot(controller), before)

    def test_checkpoint_restores_the_next_learning_steps_exactly(self):
        controller = self.controller()
        self.train(controller, "cached-inc", ("inc",))
        # A failed task leaves an explicit latent record to restore as well.
        unseen = ("abs", "inc", "double", "inc")
        controller.fit("latent-target", examples(unseen), calibrator(unseen), 2)
        self.assertIn("latent-target", controller.latent)
        with tempfile.TemporaryDirectory() as directory:
            checkpoint = Path(directory) / "controller.json"
            save_checkpoint(checkpoint, {"controller": controller.to_dict(), "next_round": 3})
            restored_state = load_checkpoint(checkpoint)
            restored = Controller.from_dict(restored_state["controller"])
            self.assertEqual(snapshot(restored), snapshot(controller))
            self.assertEqual(restored_state["next_round"], 3)
            for learner in (controller, restored):
                learner.notify_change(2)
            left, _ = self.train(controller, "cached-inc", ("inc",), 3)
            right, _ = self.train(restored, "cached-inc", ("inc",), 3)
            self.assertEqual(asdict(left), asdict(right))
            self.assertEqual(snapshot(restored), snapshot(controller))

    def test_budget_ledger_includes_search_calibration_and_management(self):
        for group in GROUPS:
            with self.subTest(group=group):
                controller = self.controller(group)
                validation = calibrator(("abs",))
                result = controller.fit("ambiguous", ((2, 2),), validation, 1)
                self.assertIsNotNone(result.program)
                self.assertEqual(sum(result.costs.values()), validation.budgets[0].spent)
                self.assertLessEqual(sum(result.costs.values()), CONFIG["work_budget_per_task"])
                self.assertGreater(result.costs["search"], 0)
                self.assertGreater(result.costs["calibration"], 0)
                self.assertGreater(result.costs["management"], 0)

    def test_partial_budget_consumption_is_accounted_when_fit_stops(self):
        # Capture the common ledger itself, including paths that stop before
        # reaching validation. The production Budget implementation is retained.
        for limit in (0, 1, 4, 16, 32, 64):
            with self.subTest(limit=limit):
                ledgers = []

                def new_budget(amount):
                    ledger = Budget(amount)
                    ledgers.append(ledger)
                    return ledger

                controller = self.controller(work_budget_per_task=limit)
                with patch("tdsi_core.controller.Budget", side_effect=new_budget):
                    result = controller.fit("small-budget", examples(("inc",)),
                                            calibrator(("inc",)), 1)
                self.assertEqual(len(ledgers), 1)
                self.assertEqual(sum(result.costs.values()), ledgers[0].spent)
                self.assertLessEqual(ledgers[0].spent, limit)
                self.assertTrue(result.exhausted)
                self.assertIsNone(result.program)

    def test_interrupted_audit_cannot_be_skipped_by_next_direct_reuse(self):
        for group in ("confidence", "tdsi"):
            with self.subTest(group=group):
                controller = self.controller(group)
                self.train(controller, "audit-target", ("inc",))

                def interrupted(program, graph, budget, inc_step):
                    budget.charge(budget.remaining + 1)
                    self.fail("the deliberately over-budget audit must stop")

                result = controller.fit("audit-target", examples(("inc",)), interrupted, 8)
                self.assertTrue(result.exhausted)
                self.assertIsNone(result.program)
                retried, validation = self.train(controller, "audit-target", ("inc",), 9)
                self.assertGreater(validation.calls, 0)
                self.assertFalse(retried.direct_reuse)

    def test_audit_remains_pending_when_budget_ends_before_callback(self):
        for group in ("confidence", "tdsi"):
            for limit in (1, 3):
                with self.subTest(group=group, limit=limit):
                    controller = self.controller(group)
                    self.train(controller, "audit-target", ("inc",))
                    validation = calibrator(("inc",))
                    controller.config["work_budget_per_task"] = limit
                    stopped = controller.fit("audit-target", examples(("inc",)), validation, 8)
                    self.assertTrue(stopped.exhausted)
                    self.assertEqual(validation.calls, 0)
                    self.assertLessEqual(sum(stopped.costs.values()), limit)
                    controller.config["work_budget_per_task"] = CONFIG["work_budget_per_task"]
                    resumed, validation = self.train(controller, "audit-target", ("inc",), 9)
                    self.assertFalse(resumed.direct_reuse)
                    self.assertGreater(validation.calls, 0)

    def test_partial_counterexample_survives_and_prevents_reauthorization(self):
        for group in ("confidence", "tdsi"):
            with self.subTest(group=group):
                controller = self.controller(group)
                # Identity is a genuine mistaken hypothesis for abs when all
                # initial observations happen to have positive inputs.
                positive = Calibration(examples(("abs",), range(4, 24)))
                first = controller.fit("abs-target", ((2, 2),), positive, 1)
                self.assertEqual(first.program, ())
                original = controller.cache["abs-target"]
                original_key = controller._key(original, "abs-target")

                def partial(program, graph, budget, inc_step):
                    budget.charge(2)
                    x, expected = -3, oracle(("abs",), -3)
                    ok = execute(program, x, graph, inc_step, budget) == expected
                    budget.charge(budget.remaining)
                    raise PartialValidation([(x, expected, ok)])

                audited = controller.fit("abs-target", ((2, 2),), partial, 8)
                self.assertTrue(audited.exhausted)
                self.assertEqual(audited.counterexamples, 1)
                self.assertEqual(controller.records[original_key].failures, 1)
                self.assertIn((-3, 3), map(tuple, controller.latent["abs-target"]["counterexamples"]))
                self.assertFalse(controller._authorized(original, "abs-target"))
                self.assertEqual(controller.graph.get(original).status, "suspended")
                self.assertTrue(controller.events[-1]["deferred_dependency_scan"])

                # Positive observations alone cannot erase an exact known
                # counterexample to the same immutable implementation/contract.
                retried = controller.fit("abs-target", ((2, 2),), positive, 9)
                self.assertFalse(retried.direct_reuse)
                self.assertNotEqual(controller.cache["abs-target"], original)
                self.assertFalse(controller._authorized(original, "abs-target"))
                self.assertEqual(controller.records[original_key].failures, 1)
                self.assertEqual(execute(retried.program, -50, controller.graph), 50)

    def test_deferred_invalidation_blocks_nested_capability_after_restore(self):
        controller = self.controller(max_calls=2)
        base_reference = ("abs", "double", "inc")
        parent_reference = base_reference + ("square",)
        base_examples = examples(base_reference, (2, 3))
        parent_examples = examples(parent_reference, (2, 3))
        base = controller.fit("base", base_examples,
                              Calibration(examples(base_reference, range(4, 24))), 1)
        self.assertEqual(base.program, ("double", "inc"))
        base_id = controller.cache["base"]
        parent = controller.fit("parent", parent_examples,
                                Calibration(examples(parent_reference, range(4, 24))), 2)
        self.assertIsNotNone(parent.program)
        parent_id = controller.cache["parent"]
        self.assertIn(base_id, controller.graph.dependencies(parent_id, transitive=True))
        self.assertTrue(controller._authorized(parent_id, "parent"))

        def interrupted_counterexample(program, graph, budget, inc_step):
            budget.charge(2)
            expected = oracle(base_reference, -3)
            ok = execute(program, -3, graph, inc_step, budget) == expected
            budget.charge(budget.remaining)
            raise PartialValidation([(-3, expected, ok)])

        result = controller.fit("base", base_examples, interrupted_counterexample, 8)
        self.assertTrue(result.exhausted)
        # There is no budget for a full dependency scan, so lifecycle status
        # can lag while the contextual dispatch permission must already stop.
        self.assertEqual(controller.graph.get(parent_id).status, "trusted")
        self.assertFalse(controller._authorized(parent_id, "parent"))
        restored = Controller.from_dict(json.loads(snapshot(controller)))
        self.assertFalse(restored._authorized(parent_id, "parent"))
        self.assertEqual(snapshot(restored), snapshot(controller))
        before = snapshot(restored)
        predicted = restored.predict_program("parent", examples(parent_reference), Budget(1000))
        self.assertIsNone(predicted)
        self.assertEqual(snapshot(restored), before)


if __name__ == "__main__":
    unittest.main()
