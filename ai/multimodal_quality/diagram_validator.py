"""Diagram specification validator for Visual Learning Engine outputs."""

from __future__ import annotations

from typing import Any


def validate_diagram_spec(diagram_spec: dict[str, Any] | None) -> dict[str, Any]:
    """Verify diagram nodes, edge endpoints, and accessible text alternative."""
    if not isinstance(diagram_spec, dict) or not diagram_spec.get("ok"):
        return {"valid": False, "issues": ["Diagram specification is missing or marked invalid."]}

    nodes = diagram_spec.get("nodes") or []
    edges = diagram_spec.get("edges") or []
    node_ids = {n.get("id") for n in nodes if isinstance(n, dict) and n.get("id")}
    issues: list[str] = []

    if not node_ids:
        issues.append("Diagram contains no valid nodes.")
    for edge in edges:
        src = edge.get("source")
        tgt = edge.get("target")
        if src not in node_ids or tgt not in node_ids:
            issues.append(f"Invalid diagram edge '{src}' -> '{tgt}': endpoint not in nodes.")
    if not str(diagram_spec.get("text_alternative") or "").strip():
        issues.append("Diagram is missing an accessible text_alternative.")

    return {"valid": len(issues) == 0, "issues": issues}
