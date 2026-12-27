"""Structured Visual Learning Engine grounded in ConceptGraph."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph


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
    node_ids = [root_concept] + [c for c in prereqs + dependents if c != root_concept]

    nodes = [
        {
            "id": nid,
            "label": active_graph.nodes[nid].name,
            "subject": active_graph.nodes[nid].subject,
            "lesson_id": active_graph.nodes[nid].lesson_id or lesson_id,
        }
        for nid in node_ids
    ]

    edges: list[dict[str, str]] = []
    for p in prereqs:
        edges.append({"source": p, "relation": "prerequisite_of", "target": root_concept})
    for d in dependents:
        edges.append({"source": root_concept, "relation": "leads_to", "target": d})

    valid_ids = {n["id"] for n in nodes}
    validated_edges = [e for e in edges if e["source"] in valid_ids and e["target"] in valid_ids]

    text_alt = (
        f"{diagram_type.replace('_', ' ').title()} for {root_concept}: "
        + (f"Prerequisites: {', '.join(prereqs)}. " if prereqs else "")
        + (f"Leads to: {', '.join(dependents)}." if dependents else "No downstream concepts.")
    )

    return {
        "ok": True,
        "diagram_type": diagram_type,
        "root_concept": root_concept,
        "lesson_id": lesson_id or active_graph.nodes[root_concept].lesson_id,
        "nodes": nodes,
        "edges": validated_edges,
        "text_alternative": text_alt.strip(),
        "validated": True,
        "source": "local_concept_graph_visual",
    }
