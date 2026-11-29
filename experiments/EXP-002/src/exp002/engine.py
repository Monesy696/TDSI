"""EXP-002-A development runner: bounded typed DSL and cumulative accounting."""
import copy
import json
import math
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import product

PRIMITIVES = {
    "scalar": ("add", "mul", "neg", "sq"),
    "pair": ("map_add", "map_mul", "reverse", "sort"),
}
ARMS = ("flat", "global", "cache", "dynamic", "dynamic_no_gate", "dynamic_no_transfer")

class Exhausted(Exception):
    pass

class Meter:
    def __init__(self, limit, per_task):
        self.limit, self.per_task = limit, per_task
        self.counts = Counter()
        self.task_start = 0
    @property
    def used(self):
        return sum(self.counts.values())
    def begin(self):
        self.task_start = self.used
    def charge(self, category, n=1):
        if n < 0:
            raise ValueError("negative charge")
        if self.used + n > self.limit:
            raise Exhausted("cumulative_budget")
        if self.used + n - self.task_start > self.per_task:
            raise Exhausted("task_budget")
        self.counts[category] += n

@dataclass
class Node:
    id: str
    kind: str
    program: tuple
    flat: tuple
    cases: tuple
    dependencies: tuple
    versions: dict
    authorized: bool = True
    evidence: tuple = ()
    context: int = 0

def execute(program, x, kind, drift, meter):
    # Learner backend; oracle.py does not call or import this function.
    value = x if kind == "scalar" else tuple(x)
    for symbol in program:
        meter.charge("atomic_execution")
        if symbol == "add":
            value = (value + (2 if drift else 1)) % 11
        elif symbol == "mul":
            value = (value * 2) % 11
        elif symbol == "neg":
            value = (-value) % 11
        elif symbol == "sq":
            value = (value * value) % 11
        elif symbol == "map_add":
            value = tuple((v + (2 if drift else 1)) % 11 for v in value)
        elif symbol == "map_mul":
            value = tuple(2 * v % 11 for v in value)
        elif symbol == "reverse":
            value = tuple(reversed(value))
        elif symbol == "sort":
            value = tuple(sorted(value))
        else:
            raise ValueError(symbol)
    return value

class Agent:
    def __init__(self, arm, limit=150000, per_task=5000, max_depth=5, max_nodes=16):
        if arm not in ARMS:
            raise ValueError(arm)
        self.arm, self.max_depth, self.max_nodes = arm, max_depth, max_nodes
        self.meter = Meter(limit, per_task)
        self.nodes = {}
        self.epoch = 0
        self.next_id = 0
        self.events = []
    def log(self, action, **data):
        self.events.append({"action": action, "work": self.meter.used, **data})
    def is_dynamic(self):
        return self.arm.startswith("dynamic")
    def audit(self, node, drift):
        evidence = []
        for x, expected in node.cases:
            self.meter.charge("audit_case")
            evidence.append(execute(node.flat, x, node.kind, drift, self.meter) == expected)
        if self.is_dynamic():
            self.meter.charge("calibration", 40)
        # All-success Beta(1+n,1) quantile is a heuristic for deterministic examples.
        lower = 0.05 ** (1 / (len(evidence) + 1)) if all(evidence) else 0.0
        authorized = all(evidence) and (not self.is_dynamic() or lower >= 0.5)
        self.meter.charge("evidence_write", 1 + len(evidence))
        node.evidence = tuple(evidence)
        node.authorized = authorized
        node.context = int(drift)
        node.versions = {p: int(drift and p in ("add", "map_add")) for p in node.flat}
        self.log("audit", node=node.id, authorized=authorized, q_heuristic=lower)
    def prepare(self, kind, drift):
        changed_context = self.epoch != int(drift)
        if changed_context:
            affected = []
            for node in self.nodes.values():
                self.meter.charge("version_and_dependency_check", 1 + len(node.dependencies))
                stale = any(v != int(drift and p in ("add", "map_add")) for p, v in node.versions.items())
                if self.arm in ("global", "dynamic_no_transfer") or stale:
                    affected.append(node)
            # Pay the entire invalidation before mutating evidence or epoch.
            self.meter.charge("invalidation_write", len(affected))
            for node in affected:
                node.authorized = False
                node.evidence = ()
                self.log("invalidate", node=node.id)
            self.epoch = int(drift)
        eligible = list(PRIMITIVES[kind])
        allowed = set()
        for node in self.nodes.values():
            self.meter.charge("index_query")
            if node.kind != kind:
                continue
            gate = True
            if self.is_dynamic() and self.arm != "dynamic_no_gate":
                self.meter.charge("authorization_check", 1 + len(node.dependencies))
                gate = all(d in allowed for d in node.dependencies)
            if not node.authorized and gate:
                self.audit(node, drift)
            if node.authorized and gate:
                eligible.append(node.id)
                allowed.add(node.id)
        return eligible
    def flatten(self, program):
        result = []
        for symbol in program:
            self.meter.charge("expansion_and_length_check")
            if symbol in self.nodes:
                result.extend(self.nodes[symbol].flat)
            else:
                result.append(symbol)
            if len(result) > self.max_depth:
                return None
        return tuple(result)
    def matches(self, flat, cases, kind, drift, category):
        for x, expected in cases:
            self.meter.charge(category)
            if execute(flat, x, kind, drift, self.meter) != expected:
                return False
        return True
    def promote(self, program, flat, validation, kind, drift):
        if self.arm == "flat" or len(flat) < 2 or len(self.nodes) >= self.max_nodes:
            return
        for node in self.nodes.values():
            self.meter.charge("dedup_compare")
            if node.kind == kind and node.flat == flat and node.authorized:
                return
        self.meter.charge("store_and_index", 1 + len(flat) + len(program))
        node_id = "n%03d" % self.next_id
        node = Node(
            node_id, kind, tuple(program), flat, validation,
            tuple(s for s in program if s in self.nodes),
            {p: int(drift and p in ("add", "map_add")) for p in flat},
            evidence=(True,) * len(validation), context=int(drift),
        )
        # Every arm uses the same initial admission evidence, including its cost.
        self.meter.charge("admission_calibration", 40)
        self.nodes[node_id] = node
        self.next_id += 1
        self.log("promote", node=node_id, kind=kind, program=program, flat=flat)
    def solve(self, kind, train, validation, drift=False, learn=True):
        self.meter.begin()
        try:
            symbols = self.prepare(kind, drift)
            for length in range(1, self.max_depth + 1):
                for program in product(symbols, repeat=length):
                    self.meter.charge("candidate_expand")
                    flat = self.flatten(program)
                    if flat is None:
                        continue
                    if self.matches(flat, train, kind, drift, "train_case") and self.matches(flat, validation, kind, drift, "validation_case"):
                        if learn:
                            self.promote(program, flat, validation, kind, drift)
                        return flat, "selected"
            return None, "search_exhausted"
        except Exhausted as exc:
            self.log("budget_exhausted", reason=str(exc))
            return None, str(exc)
    def state(self):
        return {
            "arm": self.arm, "epoch": self.epoch, "next_id": self.next_id,
            "max_depth": self.max_depth, "max_nodes": self.max_nodes,
            "limit": self.meter.limit, "per_task": self.meter.per_task,
            "counts": dict(self.meter.counts),
            "nodes": [asdict(n) for n in self.nodes.values()],
        }
    def checkpoint(self):
        # Persistence accounting is included in the learning total.
        state = self.state()
        data = json.dumps(state, sort_keys=True, separators=(",", ":"))
        try:
            self.meter.begin()
            self.meter.charge("checkpoint_64bytes", math.ceil(len(data.encode()) / 64))
        except Exhausted:
            self.log("checkpoint_unfunded")
        return self.state()
    @classmethod
    def restore(cls, state, probe_budget=None):
        a = cls(state["arm"], state["limit"], state["per_task"], state["max_depth"], state["max_nodes"])
        a.epoch, a.next_id = state["epoch"], state["next_id"]
        if probe_budget is None:
            a.meter.counts = Counter(state["counts"])
        else:
            a.meter = Meter(probe_budget, probe_budget)
            a.meter.charge("restore_64bytes", math.ceil(len(json.dumps(state).encode()) / 64))
        for item in state["nodes"]:
            obj = copy.deepcopy(item)
            obj["program"] = tuple(obj["program"])
            obj["flat"] = tuple(obj["flat"])
            obj["dependencies"] = tuple(obj["dependencies"])
            obj["evidence"] = tuple(obj["evidence"])
            obj["cases"] = tuple((tuple(x) if obj["kind"] == "pair" else x, tuple(y) if obj["kind"] == "pair" else y) for x, y in obj["cases"])
            a.nodes[obj["id"]] = Node(**obj)
        return a
