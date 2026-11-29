"""Common learner with explicitly different archive/trust policies.

The controller never receives a target program or final evaluation labels.
Relation generation is the same bounded search in all four treatments. The
TDSI treatment adds selective dependency invalidation; it does not receive a
larger search budget or a privileged task oracle.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from typing import Callable

from .dsl import Budget, BudgetExceeded, ExecutionError, execute
from .graph import CapabilityGraph
from .search import synthesize
from .trust import BetaTrust


GROUPS = ("search", "skill", "confidence", "tdsi")
Validation = Callable[[tuple[str, ...], CapabilityGraph, Budget, int], list[tuple[int, int, bool]]]


class PartialValidation(BudgetExceeded):
    """An interrupted calibration preserves already observed evidence."""
    def __init__(self, evidence):
        super().__init__("calibration budget exhausted")
        self.evidence = list(evidence)


@dataclass
class FitResult:
    program: tuple[str, ...] | None
    costs: dict[str, int]
    candidates: int
    direct_reuse: bool
    counterexamples: int
    exhausted: bool


class Controller:
    def __init__(self, group: str, config: dict):
        if group not in GROUPS:
            raise ValueError(f"Unknown group {group}")
        self.group = group
        self.config = dict(config)
        self.graph = CapabilityGraph()
        self.records: dict[str, BetaTrust] = {}
        self.cache: dict[str, str] = {}
        self.latent: dict[str, dict] = {}
        self.uses: Counter = Counter()
        self.counts: Counter = Counter()
        self.inc_step = 1
        self.environment_revision = 1
        self.events: list[dict] = []
        self.blocked: dict[str, str] = {}

    def scope(self, program: tuple[str, ...]) -> str:
        expanded = self.graph.expand(program)
        # Same evidence schema. Only the version granularity differs.
        if self.group == "tdsi":
            return f"integer-v1:inc={self.inc_step if 'inc' in expanded else 'unused'}"
        return f"integer-v1:environment={self.environment_revision}"

    def _key(self, node_id: str, task_id: str) -> str:
        return f"{node_id}|{task_id}|{self.scope((node_id,))}"

    def _authorized(self, node_id: str, task_id: str) -> bool:
        if self.graph.get(node_id).status != "trusted":
            return False
        for dependency in {node_id} | (self.graph.dependencies(node_id, transitive=True) & self.graph.nodes.keys()):
            node = self.graph.get(dependency)
            if self._key(dependency, node.metadata["task_id"]) in self.blocked:
                return False
        if self.group == "skill":
            return True  # actual use is always recalibrated by this treatment
        evidence = self.records.get(self._key(node_id, task_id))
        return evidence is not None and evidence.failures == 0 and evidence.lower_bound(
            self.config["credible_confidence"]
        ) >= self.config["trust_threshold"]

    def _allowed(self, budget: Budget) -> list[str]:
        allowed = []
        for node_id, node in self.graph.nodes.items():
            budget.charge()  # archive inspection is not free
            if node.status == "trusted" and self._authorized(
                node_id, node.metadata["task_id"]
            ):
                allowed.append(node_id)
        allowed.sort(key=lambda n: (-self.uses[n], self.graph.expand((n,)),
                                    self.graph.get(n).program, n))
        return allowed[:self.config["max_macros"]]

    def _node(self, program: tuple[str, ...], task_id: str, budget: Budget) -> str:
        body = {"program": program, "task": task_id, "scope": self.scope(program)}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:20]
        node_id = "cap_" + digest
        budget.charge()
        if node_id not in self.graph.nodes:
            self.graph.add(node_id, program, metadata={"task_id": task_id})
            self.counts["nodes_created"] += 1
        return node_id

    def _revoke(self, node_id: str, reason: str, budget: Budget) -> int:
        # Charge one node/edge scan as an explicit, approximate management cost.
        scan_cost = 1 + len(self.graph.nodes) + sum(
            len(set(n.program)) for n in self.graph.nodes.values()
        )
        deferred = scan_cost > budget.remaining
        if not deferred:
            budget.charge(scan_cost)
        if self.group == "tdsi" and not deferred:
            affected = self.graph.invalidate([node_id], reason)
        else:
            self.graph.set_status(node_id, "suspended")
            affected = {node_id}
        self.counts["revoked_nodes"] += len(affected)
        self.events.append({"event": "counterexample", "node": node_id,
                            "affected": sorted(affected), "reason": reason,
                            "deferred_dependency_scan": deferred})
        return len(affected)

    def notify_change(self, inc_step: int) -> dict[str, int]:
        """Every group is given the same explicit implementation-change event."""
        if inc_step == self.inc_step:
            return {"management": 0, "invalidated": 0}
        self.inc_step = inc_step
        self.environment_revision += 1
        scan_cost = 1 + len(self.graph.nodes) + sum(
            len(set(n.program)) for n in self.graph.nodes.values()
        )
        if self.group == "tdsi":
            affected = self.graph.invalidate(["inc"], "announced inc implementation change")
        elif self.group == "confidence":
            affected = set(self.graph.nodes)
            for node_id in affected:
                self.graph.set_status(node_id, "suspended")
        else:
            affected = set()
            scan_cost = 1
        self.counts["revoked_nodes"] += len(affected)
        self.events.append({"event": "implementation_change", "inc_step": inc_step,
                            "affected": sorted(affected)})
        return {"management": scan_cost, "invalidated": len(affected)}

    def fit(self, task_id: str, examples: tuple[tuple[int, int], ...],
            validate: Validation, round_index: int) -> FitResult:
        """Learn from demonstrations and a bounded calibration callback only."""
        budget = Budget(self.config["work_budget_per_task"])
        costs: Counter = Counter(search=0, calibration=0, management=0)
        candidates = 0
        counterexamples = 0
        visible = list(examples)
        if task_id in self.latent:
            # LAU is a resumable constraint record, not a trusted solution.
            visible.extend(tuple(pair) for pair in self.latent[task_id]["counterexamples"]
                           if tuple(pair) not in visible)
            self.counts["latent_reactivations"] += 1

        def validate_and_store(program: tuple[str, ...]) -> bool:
            nonlocal counterexamples
            before = budget.spent
            node_id = None if self.group == "search" else self._node(program, task_id, budget)
            if node_id is not None:
                # One atomic ledger operation is reserved BEFORE calibration.
                # An interrupted audit cannot retain its old dispatch permission.
                budget.charge()
                self.blocked[self._key(node_id, task_id)] = "validation-in-progress"
            costs["management"] += budget.spent - before
            before = budget.spent
            complete = True
            try:
                evidence = validate(program, self.graph, budget, self.inc_step)
            except PartialValidation as exc:
                evidence, complete = exc.evidence, False
            except BudgetExceeded:
                evidence, complete = [], False
            finally:
                costs["calibration"] += budget.spent - before
            all_ok = complete and all(ok for _, _, ok in evidence) and bool(evidence)
            failures = [(x, expected) for x, expected, ok in evidence if not ok]
            counterexamples += len(failures)
            if node_id is not None:
                before = budget.spent
                # The callback meters comparison + evidence bookkeeping together.
                record = self.records.setdefault(self._key(node_id, task_id), BetaTrust())
                for x, _, ok in evidence:
                    record.observe(f"input:{x}", ok)
                all_ok = all_ok and record.failures == 0
                if all_ok:
                    self.blocked.pop(self._key(node_id, task_id), None)
                if all_ok and record.lower_bound(self.config["credible_confidence"]) >= self.config["trust_threshold"]:
                    self.graph.set_status(node_id, "trusted")
                    self.cache[task_id] = node_id
                    self.uses[node_id] += 1
                    self.counts["approved_validations"] += 1
                    self.latent.pop(task_id, None)
                elif record.failures:
                    self.blocked[self._key(node_id, task_id)] = "exact-contract-counterexample"
                    self._revoke(node_id, "calibration counterexample", budget)
                    retained = [tuple(p) for p in self.latent.get(task_id, {}).get("counterexamples", [])]
                    retained.extend(pair for pair in failures if pair not in retained)
                    self.latent[task_id] = {"counterexamples": [list(p) for p in retained],
                                            "candidate": list(program),
                                            "scope": self.scope(program)}
                else:
                    self.graph.set_status(node_id, "latent")
                    self.latent[task_id] = {"counterexamples": [],
                                            "candidate": list(program),
                                            "scope": self.scope(program)}
                costs["management"] += budget.spent - before
            visible.extend(pair for pair in failures if pair not in visible)
            if not complete:
                raise BudgetExceeded("incomplete calibration cannot authorize dispatch")
            return all_ok

        try:
            budget.charge()  # cache lookup
            costs["management"] += 1
            cached = self.cache.get(task_id)
            audit = round_index % self.config["audit_interval"] == 0
            if cached and audit and self.group in ("confidence", "tdsi"):
                # Cache inspection atomically records a due audit even when
                # there is not enough budget to begin calibration afterwards.
                self.blocked[self._key(cached, task_id)] = "audit-pending"
            if self.group != "search" and cached:
                program = self.graph.get(cached).program
                # A current contract check still happens before direct dispatch.
                budget.charge()
                costs["management"] += 1
                authorized = self._authorized(cached, task_id)
                if self.group in ("confidence", "tdsi") and authorized and not audit:
                    self.counts["direct_reuse"] += 1
                    self.uses[cached] += 1
                    return FitResult((cached,), dict(costs), 0, True, 0, False)
                if validate_and_store(program):
                    self.counts["validated_reuse"] += 1
                    # Return an explicit program; reuse after a changed version
                    # may be newly certified even if the old node is suspended.
                    return FitResult(program, dict(costs), 0, False, counterexamples, False)

            for _ in range(3):  # finite CEGIS repairs using calibration only
                before = budget.spent
                allowed = [] if self.group == "search" else self._allowed(budget)
                costs["management"] += budget.spent - before
                before = budget.spent
                result = synthesize(
                    visible, self.graph, budget, inc_step=self.inc_step,
                    max_calls=self.config["max_calls"],
                    max_expanded=self.config["max_expanded"], allowed_macros=allowed,
                )
                costs["search"] += budget.spent - before
                candidates += result.candidates
                if result.program is None:
                    if self.group != "search":
                        self.latent.setdefault(task_id, {"counterexamples": [],
                            "candidate": None, "scope": "awaiting-new-abstractions"})
                    return FitResult(None, dict(costs), candidates, False,
                                     counterexamples, result.exhausted)
                if validate_and_store(result.program):
                    self.counts["solved_by_search"] += 1
                    return FitResult(result.program, dict(costs), candidates,
                                     False, counterexamples, False)
            return FitResult(None, dict(costs), candidates, False, counterexamples, False)
        except BudgetExceeded:
            # Any partially consumed management operations must remain visible.
            costs["management"] += max(0, budget.spent - sum(costs.values()))
            return FitResult(None, dict(costs), candidates, False, counterexamples, True)

    def predict_program(self, task_id: str, examples: tuple[tuple[int, int], ...],
                        budget: Budget) -> tuple[str, ...] | None:
        """Read-only bounded inference for evaluation; never sees test labels."""
        cached = self.cache.get(task_id)
        budget.charge()
        if cached and self._authorized(cached, task_id):
            if self.group != "skill":
                return (cached,)
            # Probe evaluation has no calibration oracle. The skill baseline
            # checks every cached dispatch against its visible demonstrations.
            try:
                valid = True
                for x, expected in examples:
                    budget.charge()
                    if execute((cached,), x, self.graph, self.inc_step, budget) != expected:
                        valid = False
                        break
                if valid:
                    return (cached,)
            except ExecutionError:
                pass
        allowed = self._allowed(budget) if self.group != "search" else []
        return synthesize(examples, self.graph, budget, inc_step=self.inc_step,
                          max_calls=self.config["max_calls"],
                          max_expanded=self.config["max_expanded"],
                          allowed_macros=allowed).program

    def to_dict(self) -> dict:
        return {"schema_version": 1, "group": self.group, "config": self.config,
                "graph": self.graph.to_dict(),
                "records": {k: v.to_dict() for k, v in self.records.items()},
                "cache": self.cache, "latent": self.latent, "uses": dict(self.uses),
                "counts": dict(self.counts), "inc_step": self.inc_step,
                "environment_revision": self.environment_revision,
                "events": self.events, "blocked": self.blocked}

    @classmethod
    def from_dict(cls, state: dict) -> "Controller":
        if state.get("schema_version") != 1:
            raise ValueError("Unknown controller schema")
        result = cls(state["group"], state["config"])
        result.graph = CapabilityGraph.from_dict(state["graph"])
        result.records = {k: BetaTrust.from_dict(v) for k, v in state["records"].items()}
        result.cache = dict(state["cache"])
        result.latent = dict(state["latent"])
        result.uses = Counter(state["uses"])
        result.counts = Counter(state["counts"])
        result.inc_step = state["inc_step"]
        result.environment_revision = state["environment_revision"]
        result.events = list(state["events"])
        result.blocked = dict(state.get("blocked", {}))
        return result
