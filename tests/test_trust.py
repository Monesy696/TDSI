import math
import unittest

from tdsi_core.trust import BetaTrust, EvidenceRecord, beta_cdf, beta_quantile


class TrustTests(unittest.TestCase):
    def test_uniform_prior_and_closed_form_quantiles(self):
        trust = BetaTrust()
        self.assertEqual(trust.mean, 0.5)
        self.assertAlmostEqual(trust.lower_bound(), 0.05, places=12)
        for i in range(20):
            trust.observe(f"fresh-trial-{i}", True)
        self.assertAlmostEqual(trust.mean, 21 / 22, places=14)
        self.assertAlmostEqual(trust.lower_bound(), 0.05 ** (1 / 21), places=11)
        self.assertLess(trust.lower_bound(), 0.9)
        self.assertAlmostEqual(beta_quantile(0.05, 1, 21),
                               1 - 0.95 ** (1 / 21), places=11)

    def test_duplicate_evidence_cannot_inflate_trust(self):
        trust = BetaTrust()
        self.assertTrue(trust.observe("trial-1", True))
        self.assertFalse(trust.observe(EvidenceRecord("trial-1", True)))
        self.assertEqual(trust.count, 1)
        self.assertAlmostEqual(trust.mean, 2 / 3)
        with self.assertRaises(ValueError):
            trust.observe("trial-1", False)
        self.assertEqual(trust.failures, 0)

    def test_counterexample_reduces_bound(self):
        trust = BetaTrust()
        for i in range(12):
            trust.observe(str(i), True)
        before = trust.lower_bound()
        trust.observe("counterexample", False)
        self.assertLess(trust.lower_bound(), before)

    def test_numerical_cache_never_becomes_persistent_evidence(self):
        trust = BetaTrust()
        before = trust.to_dict()
        bound = trust.lower_bound()
        self.assertEqual(trust.to_dict(), before)
        self.assertEqual(trust.lower_bound(), bound)
        trust.observe("new-evidence", True)
        self.assertGreater(trust.lower_bound(), bound)
        restored = BetaTrust.from_dict(trust.to_dict())
        self.assertEqual(restored.lower_bound(), trust.lower_bound())

    def test_roundtrip_retains_evidence_and_conflicts(self):
        trust = BetaTrust(2, 3)
        trust.observe("one", True)
        trust.observe("two", False)
        restored = BetaTrust.from_dict(trust.to_dict())
        self.assertEqual(restored.to_dict(), trust.to_dict())
        self.assertAlmostEqual(restored.lower_bound(), trust.lower_bound())
        self.assertFalse(restored.observe("one", True))
        with self.assertRaises(ValueError):
            restored.observe("two", True)

    def test_analytic_beta_two_two(self):
        # Beta(2,2) CDF is the polynomial 3x^2 - 2x^3.
        for x in (0.01, 0.1, 0.3, 0.5, 0.8, 0.99):
            self.assertAlmostEqual(beta_cdf(x, 2, 2), 3*x*x - 2*x*x*x, places=13)
        self.assertAlmostEqual(beta_quantile(0.5, 100, 100), 0.5, places=11)

    def test_invalid_values_fail_explicitly(self):
        for value in (0, -1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                BetaTrust(value, 1)
        for confidence in (0, 1, -0.1, math.nan):
            with self.assertRaises(ValueError):
                BetaTrust().lower_bound(confidence)
        with self.assertRaises(ValueError):
            BetaTrust().observe("fake-bool", 1)


if __name__ == "__main__":
    unittest.main()
