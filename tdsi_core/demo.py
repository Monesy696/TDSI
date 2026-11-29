"""Small executable mechanism demonstration, not a TDSI efficacy experiment."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .dsl import execute
from .graph import CapabilityGraph
from .memory import load_checkpoint, save_checkpoint
from .trust import BetaTrust


def run_demo(output_dir: str | Path) -> dict[str, Any]:
    """Demonstrate evidence, recursive reuse, targeted revocation and recovery.

    The examples are deliberately simple and constructed. Passing them checks
    implementation behavior; it does not establish open-ended learning, novel
    abstraction discovery, or calibration on unknown tasks. A stable-context
    Beta estimate is shown as an illustration, never reused after version change.
    """
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    graph = CapabilityGraph()
    graph.add("increase_then_double", ("inc", "double"), context="demo-v1")
    graph.add("nested_square", ("increase_then_double", "square"), context="demo-v1")
    graph.add("independent_magnitude", ("abs", "double"), context="demo-v1")

    expected_functions = {
        "increase_then_double": lambda x: 2 * (x + 1),
        "nested_square": lambda x: (2 * (x + 1)) ** 2,
        "independent_magnitude": lambda x: 2 * abs(x),
    }
    evidence: dict[str, BetaTrust] = {}
    for node_id, expected in expected_functions.items():
        ledger = BetaTrust()
        for x in range(-10, 10):
            observed = execute((node_id,), x, graph=graph, inc_step=1)
            ledger.observe(f"demo-v1:{node_id}:input-{x}", observed == expected(x))
        evidence[node_id] = ledger
        if ledger.lower_bound() >= 0.8:
            graph.set_status(node_id, "trusted")

    selected = evidence["increase_then_double"]
    count_before_replay = selected.count
    duplicate_added = selected.observe("demo-v1:increase_then_double:input-0", True)
    before_states = {name: node.status for name, node in graph.nodes.items()}
    before_outputs = {name: execute((name,), 3, graph=graph, inc_step=1)
                      for name in graph.nodes}
    after_outputs = {name: execute((name,), 3, graph=graph, inc_step=2)
                     for name in graph.nodes}

    # The environment explicitly reports inc implementation version 1 -> 2.
    # Evidence from version 1 is retained for audit, but no longer authorizes
    # the affected capability implementations in version 2.
    affected = graph.invalidate(["inc"], "observed primitive version 1 -> 2")
    state = {
        "demo_schema": 1,
        "graph": graph.to_dict(),
        "primitive_versions": {"inc": 2},
        "archived_evidence": {f"{name}@inc-v1": ledger.to_dict()
                              for name, ledger in evidence.items()},
        "pending_goals": [{"node": name, "action": "revalidate or resynthesize",
                           "trigger": "primitive change"}
                          for name in sorted(affected)],
        "current_authorizations": {
            name: node.status == "trusted" for name, node in graph.nodes.items()
        },
    }
    checkpoint_path = directory / "demo_checkpoint.json"
    digest = save_checkpoint(checkpoint_path, state)
    restored = load_checkpoint(checkpoint_path)
    restored_graph = CapabilityGraph.from_dict(restored["graph"])
    restored_ledger = BetaTrust.from_dict(
        restored["archived_evidence"]["increase_then_double@inc-v1"]
    )
    restoration_ok = (
        restored == state
        and restored_graph.expand(("nested_square",)) == ("inc", "double", "square")
        and restored_ledger.to_dict() == selected.to_dict()
    )
    summary: dict[str, Any] = {
        "kind": "mechanism_demonstration",
        "scientific_claim": "implementation checks only; not evidence of TDSI superiority",
        "node_count": len(graph),
        "maximum_abstraction_depth": max(n.depth for n in graph.nodes.values()),
        "version_1_evidence": {
            "successes": selected.successes,
            "failures": selected.failures,
            "posterior_mean": selected.mean,
            "one_sided_95pct_posterior_lower": selected.lower_bound(),
            "statistical_caveat": "constructed examples; independence and population representativeness are not established",
        },
        "duplicate_evidence_added": duplicate_added,
        "evidence_count_unchanged": selected.count == count_before_replay,
        "states_before": before_states,
        "outputs_before_inc_change_at_x3": before_outputs,
        "outputs_after_inc_change_at_x3": after_outputs,
        "invalidated_nodes": sorted(affected),
        "states_after": {name: node.status for name, node in graph.nodes.items()},
        "unaffected_node_still_authorized": graph.get("independent_magnitude").status == "trusted",
        "checkpoint_restoration_ok": restoration_ok,
        "checkpoint_sha256": digest,
        "checkpoint_path": str(checkpoint_path.resolve()),
    }
    (directory / "demo_result.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary
