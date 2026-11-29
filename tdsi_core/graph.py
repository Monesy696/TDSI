"""Sparse capability dependency graph with immutable implementations.

Nodes are explicit programs, not biological neurons. `status` is a lifecycle
hint: permission still requires controller-owned evidence for a context/version.
Definitions cannot be overwritten; a revised implementation gets a new node ID.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
from types import MappingProxyType
from typing import Any, Iterable, Mapping


PRIMITIVES = ("inc", "dec", "double", "neg", "abs", "square")
STATUSES = frozenset(("candidate", "trusted", "latent", "suspended"))


class GraphError(ValueError):
    """Invalid capability structure or dependency reference."""


@dataclass(frozen=True)
class CapabilityNode:
    id: str
    program: tuple[str, ...]
    context: str
    depth: int
    status: str
    metadata: dict[str, Any]
    revision: int = 1


class CapabilityGraph:
    def __init__(self) -> None:
        self._nodes: dict[str, CapabilityNode] = {}
        self._dependents: dict[str, set[str]] = {}

    @property
    def nodes(self) -> Mapping[str, CapabilityNode]:
        return MappingProxyType(self._nodes)

    def __len__(self) -> int:
        return len(self._nodes)

    def __iter__(self):
        return iter(self._nodes)

    def add(self, node_id: str, program: Iterable[str], context: str = "default",
            metadata: dict[str, Any] | None = None) -> CapabilityNode:
        if not isinstance(node_id, str) or not node_id or node_id in PRIMITIVES:
            raise GraphError("node ID must be nonempty and distinct from primitives")
        if node_id in self._nodes:
            raise GraphError(f"node already exists; create a new version ID: {node_id}")
        if isinstance(program, (str, bytes)):
            raise GraphError("program must be a sequence of tokens, not a string")
        definition = tuple(program)
        if not isinstance(context, str) or not context:
            raise GraphError("context must be a nonempty string")
        for token in definition:
            if not isinstance(token, str) or not token:
                raise GraphError("program tokens must be nonempty strings")
            if token == node_id:
                raise GraphError(f"cyclic self-reference: {node_id}")
            if token not in PRIMITIVES and token not in self._nodes:
                raise GraphError(f"unknown dependency: {token}")
        try:
            copied_metadata = json.loads(json.dumps(metadata or {}, allow_nan=False))
        except (ValueError, TypeError) as error:
            raise GraphError("metadata must contain finite JSON data") from error
        if not isinstance(copied_metadata, dict):
            raise GraphError("metadata must be an object")
        depth = 1 + max((self._nodes[t].depth for t in definition
                         if t in self._nodes), default=0)
        node = CapabilityNode(node_id, definition, context, depth, "candidate",
                              copied_metadata)
        self._nodes[node_id] = node
        for dependency in set(definition):
            self._dependents.setdefault(dependency, set()).add(node_id)
        return node

    def get(self, node_id: str) -> CapabilityNode:
        try:
            return self._nodes[node_id]
        except KeyError as error:
            raise GraphError(f"unknown capability: {node_id}") from error

    def set_status(self, node_id: str, status: str) -> CapabilityNode:
        if status not in STATUSES:
            raise GraphError(f"unknown lifecycle status: {status}")
        node = replace(self.get(node_id), status=status)
        self._nodes[node_id] = node
        return node

    def expand(self, program: Iterable[str], max_steps: int = 100_000) -> tuple[str, ...]:
        """Expand a program without authorizing it; candidate verification uses this.

        The expansion limit protects against exponentially large nested macros.
        A separate structural visit bound also catches exponentially duplicated
        identity macros, which produce no primitives. Execution cost must still
        be charged by the DSL interpreter.
        """
        if isinstance(program, (str, bytes)):
            raise GraphError("program must be a token sequence")
        if type(max_steps) is not int or max_steps < 0:
            raise GraphError("max_steps must be a nonnegative integer")
        result: list[str] = []
        # Explicit stack avoids recursion-limit dependence for deep valid graphs.
        definition = tuple(program)
        # Exit frames make cycle detection linear in the number of visits;
        # copying an ancestor tuple at each level would be quadratic for a
        # deeply nested but otherwise tiny program.
        stack: list[tuple[str, bool]] = [(t, False) for t in reversed(definition)]
        active: set[str] = set()
        visit_limit = 4 * max_steps + len(self._nodes) + len(definition) + 1
        visits = 0
        while stack:
            token, exiting = stack.pop()
            if exiting:
                active.remove(token)
                continue
            visits += 1
            if visits > visit_limit:
                raise GraphError("macro expansion structural traversal limit exceeded")
            if token in PRIMITIVES:
                if len(result) >= max_steps:
                    raise GraphError("expanded program exceeds max_steps")
                result.append(token)
                continue
            if token in active:
                raise GraphError(f"cyclic dependency: {token}")
            node = self.get(token)
            active.add(token)
            stack.append((token, True))
            stack.extend((t, False) for t in reversed(node.program))
        return tuple(result)

    def dependencies(self, node_id: str, transitive: bool = False) -> set[str]:
        node = self.get(node_id)
        result: set[str] = set(node.program)
        if transitive:
            pending = list(result)
            while pending:
                current = pending.pop()
                if current in self._nodes:
                    unseen = set(self._nodes[current].program) - result
                    result.update(unseen)
                    pending.extend(unseen)
        return result

    def invalidate(self, changed_ids: Iterable[str], reason: str) -> set[str]:
        """Suspend changed macros and all descendants; preserve decompositions.

        Primitive changes suspend their dependent macros. Alternative routes are
        separate nodes and remain available when they do not use changed IDs.
        """
        if isinstance(changed_ids, str):
            changed_ids = (changed_ids,)
        pending = list(changed_ids)
        unknown = [i for i in pending if i not in PRIMITIVES and i not in self._nodes]
        if unknown:
            raise GraphError(f"unknown changed dependencies: {unknown}")
        visited: set[str] = set()
        affected: set[str] = set()
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            if current in self._nodes:
                affected.add(current)
            pending.extend(sorted(self._dependents.get(current, ())))
        for node_id in affected:
            node = self._nodes[node_id]
            metadata = dict(node.metadata)
            metadata["suspension_reason"] = str(reason)
            self._nodes[node_id] = replace(node, status="suspended", metadata=metadata)
        return affected

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "nodes": [
                {"id": n.id, "program": list(n.program), "context": n.context,
                 "depth": n.depth, "status": n.status, "metadata": n.metadata,
                 "revision": n.revision}
                for n in self._nodes.values()
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CapabilityGraph":
        if not isinstance(data, dict):
            raise GraphError("graph state must be an object")
        if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise GraphError("unsupported graph schema")
        records = data.get("nodes")
        if not isinstance(records, list):
            raise GraphError("nodes must be a list")
        result = cls()
        pending: dict[str, dict[str, Any]] = {}
        for record in records:
            node_id = record["id"]
            if not isinstance(node_id, str) or not node_id or node_id in PRIMITIVES:
                raise GraphError("invalid serialized node ID")
            if node_id in pending:
                raise GraphError("duplicate node ID")
            if not isinstance(record.get("program"), list):
                raise GraphError("serialized program must be a list")
            if any(not isinstance(t, str) or not t for t in record["program"]):
                raise GraphError("invalid serialized program token")
            if record.get("status") not in STATUSES:
                raise GraphError("invalid serialized lifecycle state")
            if type(record.get("revision")) is not int or record["revision"] != 1:
                raise GraphError("immutable node definitions require revision 1 and distinct version IDs")
            if type(record.get("depth")) is not int or record["depth"] < 1:
                raise GraphError("invalid serialized depth")
            pending[node_id] = record
        all_ids = set(pending) | set(PRIMITIVES)
        for record in records:
            missing = set(record["program"]) - all_ids
            if missing:
                raise GraphError(f"missing serialized dependencies: {missing}")
        while pending:
            ready = [i for i, r in pending.items()
                     if all(t in PRIMITIVES or t in result._nodes for t in r["program"])]
            if not ready:
                raise GraphError("cyclic serialized graph")
            for node_id in ready:
                record = pending.pop(node_id)
                node = result.add(node_id, record["program"], record["context"], record["metadata"])
                if node.depth != record["depth"]:
                    raise GraphError("serialized depth disagrees with dependencies")
                result.set_status(node_id, record["status"])
        # Topological batches are needed to validate arbitrary serialized order,
        # but are not the archive's insertion order. Preserve that recorded
        # order so a checkpoint resumes iteration and serialization exactly.
        # The reverse dependency index already contains the validated graph.
        result._nodes = {record["id"]: result._nodes[record["id"]]
                         for record in records}
        return result
