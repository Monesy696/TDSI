"""Information-boundary and independent-specification tests for EXP-001."""

import random
import unittest

from tdsi_core.dsl import execute
from tdsi_core.world import BASE, TRANSFER, make_task, oracle, probe_tasks, task_stream


class WorldTests(unittest.TestCase):
    def test_demonstration_calibration_and_final_inputs_are_disjoint(self):
        for task in task_stream(19, repeats=2) + probe_tasks(19):
            demo = {x for x, _ in task.demonstrations}
            calibration = {x for x, _ in task.calibration}
            final = {x for x, _ in task.test}
            self.assertEqual(demo, {-3, -1, 0, 2})
            self.assertEqual(len(calibration), 16)
            self.assertEqual(len(final), 20)
            self.assertFalse(demo & calibration)
            self.assertFalse(demo & final)
            self.assertFalse(calibration & final)
            self.assertTrue(all(9 <= abs(x) <= 24 for x in calibration))
            self.assertTrue(all(25 <= abs(x) <= 40 for x in final))

    def test_seed_reproducibility_and_paired_arm_inputs(self):
        stream = task_stream(7)
        self.assertEqual(stream, task_stream(7))
        self.assertNotEqual(stream, task_stream(8))
        self.assertEqual(probe_tasks(7), probe_tasks(7))
        self.assertEqual(len(stream), 2 * (len(BASE) + len(TRANSFER)) * 2)
        self.assertEqual(sum(t.phase == "stable" for t in stream), len(BASE) * 2)
        self.assertEqual(sum(t.phase == "transfer" for t in stream), len(TRANSFER) * 2)
        self.assertEqual(sum(t.phase == "changed" for t in stream),
                         (len(BASE) + len(TRANSFER)) * 2)

    def test_oracle_matches_hand_calculated_results(self):
        self.assertEqual(oracle(("inc", "double"), 3), 8)
        self.assertEqual(oracle(("double", "inc"), 3), 7)
        self.assertEqual(oracle(("abs", "inc", "double", "inc"), -3), 9)
        self.assertEqual(oracle(("square", "dec", "double", "inc"), -3), 17)
        self.assertEqual(oracle(("neg", "dec", "double", "dec"), 3), -9)
        with self.assertRaises(ValueError):
            oracle(("unknown",), 1)
        with self.assertRaises(ValueError):
            oracle(("square",), 1001)

    def test_actuator_drift_does_not_change_the_reference_target(self):
        task = make_task(("inc",), "changed", random.Random(0))
        before = (task.demonstrations, task.calibration, task.test)
        for x, expected in task.demonstrations + task.calibration + task.test:
            self.assertEqual(expected, x + 1)
            self.assertEqual(oracle(task.reference, x), x + 1)
            self.assertEqual(execute(("inc",), x, inc_step=2), x + 2)
            self.assertEqual(execute(("inc", "dec"), x, inc_step=2), expected)
        self.assertEqual(before, (task.demonstrations, task.calibration, task.test))

    def test_all_tasks_and_probes_are_inside_the_declared_integer_domain(self):
        for task in task_stream(4) + probe_tasks(4):
            for x, y in task.demonstrations + task.calibration + task.test:
                self.assertLessEqual(abs(y), 1_000_000)
                self.assertEqual(oracle(task.reference, x), y)

    def test_repeated_target_keeps_opaque_id_without_adding_a_new_discovery(self):
        program = BASE[0]
        first = make_task(program, "stable", random.Random(1))
        later = make_task(program, "changed", random.Random(2))
        self.assertEqual(first.task_id, later.task_id)
        self.assertNotEqual(first.calibration, later.calibration)
        with self.assertRaises(ValueError):
            task_stream(0, repeats=0)


if __name__ == "__main__":
    unittest.main()
