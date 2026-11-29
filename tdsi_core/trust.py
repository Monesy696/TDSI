"""Evidence-backed reliability estimates; estimates are not execution permissions.

The Beta-Bernoulli model assumes independent trials from a stationary context and
implementation. Controllers must separate contexts/versions and prevent evaluation
leakage. A posterior credible bound is Bayesian, not a distribution-free guarantee
or an anytime-valid frequentist confidence sequence.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    success: bool

    def __post_init__(self) -> None:
        if not isinstance(self.evidence_id, str) or not self.evidence_id:
            raise ValueError("evidence_id must be a nonempty string")
        if type(self.success) is not bool:
            raise ValueError("success must be a bool")


def _positive(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def _beta_fraction(a: float, b: float, x: float) -> float:
    """Modified Lentz evaluation of the incomplete-beta continued fraction."""
    minimum = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < minimum:
        d = minimum
    d = 1.0 / d
    result = d
    for m in range(1, 513):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < minimum:
            d = minimum
        c = 1.0 + aa / c
        if abs(c) < minimum:
            c = minimum
        d = 1.0 / d
        result *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < minimum:
            d = minimum
        c = 1.0 + aa / c
        if abs(c) < minimum:
            c = minimum
        d = 1.0 / d
        delta = d * c
        result *= delta
        if abs(delta - 1.0) < 3e-14:
            return result
    raise ArithmeticError("incomplete beta continued fraction did not converge")


def beta_cdf(x: float, alpha: float, beta: float) -> float:
    """Regularized incomplete beta, evaluated without third-party dependencies."""
    alpha, beta = _positive(alpha, "alpha"), _positive(beta, "beta")
    if not math.isfinite(x) or not 0 <= x <= 1:
        raise ValueError("x must lie in [0, 1]")
    if x in (0.0, 1.0):
        return float(x)
    factor = math.exp(
        math.lgamma(alpha + beta) - math.lgamma(alpha) - math.lgamma(beta)
        + alpha * math.log(x) + beta * math.log1p(-x)
    )
    if x < (alpha + 1.0) / (alpha + beta + 2.0):
        value = factor * _beta_fraction(alpha, beta, x) / alpha
    else:
        value = 1.0 - factor * _beta_fraction(beta, alpha, 1.0 - x) / beta
    return min(1.0, max(0.0, value))


def beta_quantile(probability: float, alpha: float, beta: float) -> float:
    """Inverse Beta CDF using 60 bisections; floating-point CDF error remains."""
    alpha, beta = _positive(alpha, "alpha"), _positive(beta, "beta")
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("probability must lie in [0, 1]")
    if probability in (0.0, 1.0):
        return float(probability)
    low, high = 0.0, 1.0
    for _ in range(60):
        middle = (low + high) / 2.0
        if beta_cdf(middle, alpha, beta) < probability:
            low = middle
        else:
            high = middle
    # Return the lower bracket so finite arithmetic does not round the bound up.
    return low


class BetaTrust:
    """A deduplicated evidence ledger for ONE context and implementation version.

    `observe` returns True for newly added evidence and False for an identical
    replay. Reusing an ID for the opposite outcome raises ValueError. IDs cannot
    manufacture independence: the controller must assign them to distinct trials.
    """

    def __init__(self, alpha_prior: float = 1.0, beta_prior: float = 1.0) -> None:
        self.alpha_prior = _positive(alpha_prior, "alpha_prior")
        self.beta_prior = _positive(beta_prior, "beta_prior")
        self._records: dict[str, EvidenceRecord] = {}
        self._successes = 0
        self._failures = 0
        self._lower_cache: dict[tuple[float, float, float], float] = {}

    def observe(self, evidence_id: str | EvidenceRecord,
                success: bool | None = None) -> bool:
        if isinstance(evidence_id, EvidenceRecord):
            if success is not None:
                raise ValueError("pass either a record or an id/outcome pair")
            record = evidence_id
        else:
            record = EvidenceRecord(evidence_id, success)  # type: ignore[arg-type]
        previous = self._records.get(record.evidence_id)
        if previous is not None:
            if previous != record:
                raise ValueError(f"conflicting evidence ID: {record.evidence_id}")
            return False
        self._records[record.evidence_id] = record
        self._successes += int(record.success)
        self._failures += int(not record.success)
        self._lower_cache.clear()
        return True

    @property
    def successes(self) -> int:
        return self._successes

    @property
    def failures(self) -> int:
        return self._failures

    @property
    def count(self) -> int:
        return len(self._records)

    @property
    def alpha(self) -> float:
        return self.alpha_prior + self.successes

    @property
    def beta(self) -> float:
        return self.beta_prior + self.failures

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def records(self) -> tuple[EvidenceRecord, ...]:
        return tuple(self._records.values())

    def lower_bound(self, confidence: float = 0.95) -> float:
        """One-sided posterior credible lower bound; NOT proof of correctness."""
        if not math.isfinite(confidence) or not 0 < confidence < 1:
            raise ValueError("confidence must lie strictly between 0 and 1")
        key = (self.alpha, self.beta, confidence)
        if key not in self._lower_cache:
            # Bounded numerical memoization only; not evidence or persistent state.
            if len(self._lower_cache) >= 16:
                self._lower_cache.clear()
            self._lower_cache[key] = beta_quantile(1.0 - confidence, self.alpha, self.beta)
        return self._lower_cache[key]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "alpha_prior": self.alpha_prior,
            "beta_prior": self.beta_prior,
            "evidence": [{"evidence_id": r.evidence_id, "success": r.success}
                         for r in self.records],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BetaTrust":
        if not isinstance(data, dict):
            raise ValueError("trust state must be an object")
        if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise ValueError("unsupported trust schema")
        result = cls(data["alpha_prior"], data["beta_prior"])
        if not isinstance(data.get("evidence"), list):
            raise ValueError("evidence must be a list")
        for item in data["evidence"]:
            record = EvidenceRecord(item["evidence_id"], item["success"])
            if not result.observe(record):
                raise ValueError("serialized ledger contains duplicate evidence IDs")
        return result
