"""Structured Visual Learning Engine grounded in ConceptGraph."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph


_CURATED_FORMULAS: dict[str, dict[str, Any]] = {
    "Electric Current": {"formula": "I = Q / t", "variables": ["I: Current (A)", "Q: Charge (C)", "t: Time (s)"]},
    "Voltage": {"formula": "V = I * R", "variables": ["V: Voltage (V)", "I: Current (A)", "R: Resistance (Ohm)"]},
    "Resistance": {"formula": "R = V / I", "variables": ["R: Resistance (Ohm)", "V: Voltage (V)", "I: Current (A)"]},
    "Force and Pressure": {"formula": "P = F / A", "variables": ["P: Pressure (Pa)", "F: Force (N)", "A: Area (m^2)"]},
}


def generate_visual_diagram_spec(
    *,
    root_concept: str,
    diagram_type: str = "concept_map",
    lesson_id: str | None = None,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Generate validated diagram specifications from ConceptGraph with text alternatives."""
    active_graph = graph or build_class8_curriculum_graph()

    if root_concept not in active_graph.nodes:
        return {
            "ok": False,
            "diagram_type": diagram_type,
            "error": f"Concept '{root_concept}' not found in ConceptGraph; refusing to invent diagram.",
        }

    prereqs = active_graph.get_prerequisites(root_concept)
    dependents = active_graph.get_dependents(root_concept)
    confused = active_graph.get_confused_with(root_concept)

    if diagram_type == "process_flow":
        node_ids = active_graph.get_learning_sequence(root_concept)
        edges = [
            {"source": node_ids[i], "relation": "next_step", "target": node_ids[i + 1]}
            for i in range(len(node_ids) - 1)
        ]
    elif diagram_type == "comparison":
        node_ids = [root_concept] + [c for c in confused if c != root_concept]
        edges = [
            {"source": root_concept, "relation": "commonly_confused_with", "target": c}
            for c in confused if c != root_concept
        ]
    else:
        node_ids = [root_concept] + [c for c in prereqs + dependents if c != root_concept]
        edges = [{"source": p, "relation": "prerequisite_of", "target": root_concept} for p in prereqs]
        edges.extend({"source": root_concept, "relation": "leads_to", "target": d} for d in dependents)

    nodes = [
        {
            "id": nid,
            "label": active_graph.nodes[nid].name,
            "subject": active_graph.nodes[nid].subject,
            "lesson_id": active_graph.nodes[nid].lesson_id or lesson_id,
        }
        for nid in node_ids if nid in active_graph.nodes
    ]

    valid_ids = {n["id"] for n in nodes}
    validated_edges = [e for e in edges if e["source"] in valid_ids and e["target"] in valid_ids]
    formula_info = _CURATED_FORMULAS.get(root_concept) if diagram_type == "formula_breakdown" else None

    text_alt = (
        f"{diagram_type.replace('_', ' ').title()} for {root_concept}: "
        + (f"Sequence: {' -> '.join(node_ids)}. " if diagram_type == "process_flow" else "")
        + (f"Compared with: {', '.join(confused)}. " if diagram_type == "comparison" and confused else "")
        + (f"Formula: {formula_info['formula']}. " if formula_info else "")
        + (f"Prerequisites: {', '.join(prereqs)}. " if prereqs and diagram_type == "concept_map" else "")
        + (f"Leads to: {', '.join(dependents)}." if dependents and diagram_type == "concept_map" else "")
    )

    return {
        "ok": True,
        "diagram_type": diagram_type,
        "root_concept": root_concept,
        "lesson_id": lesson_id or active_graph.nodes[root_concept].lesson_id,
        "nodes": nodes,
        "edges": validated_edges,
        "formula_breakdown": formula_info,
        "text_alternative": text_alt.strip(),
        "validated": True,
        "source": "local_concept_graph_visual",
    }
