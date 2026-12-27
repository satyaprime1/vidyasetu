"""Cross-disciplinary project intelligence grounded in ConceptGraph."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

_CROSS_DISCIPLINARY_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "title": "Voltage-Current-Resistance Linear Relationship Lab",
        "subjects": ["Physics (Electricity)", "Mathematics (Linear Equations)"],
        "concepts": ["Voltage", "Electric Current", "Resistance", "Linear Equations"],
        "project_id": "proj_elec_led_circuit",
        "connection_explanation": "Plot battery voltage vs. LED/resistor current to observe linear proportionality.",
    },
    {
        "title": "Energy-Saving Automatic Corridor Light",
        "subjects": ["Physics (Electricity & Light)", "Environmental Studies"],
        "concepts": ["Electric Current", "Reflection of Light", "Resistance"],
        "project_id": "proj_elec_night_light",
        "connection_explanation": "Apply light-sensing circuits to reduce unnecessary daytime electricity consumption.",
    },
    {
        "title": "Ramp Distance Data Analysis",
        "subjects": ["Physics (Friction)", "Mathematics (Data Analysis)"],
        "concepts": ["Friction", "Force and Pressure"],
        "project_id": "proj_friction_ramp",
        "connection_explanation": "Measure multiple trials across surfaces and compute mean stopping distance.",
    },
)


def find_cross_subject_projects(
    studied_concepts: list[str] | None = None,
    *,
    graph: ConceptGraph | None = None,
) -> list[dict[str, Any]]:
    """Recommend meaningful cross-disciplinary projects using ConceptGraph links."""
    active_graph = graph or build_class8_curriculum_graph()
    target = {c.strip().lower() for c in (studied_concepts or []) if c}

    results: list[dict[str, Any]] = []
    for item in _CROSS_DISCIPLINARY_TEMPLATES:
        item_concepts = {c.lower() for c in item["concepts"]}
        if not target or (item_concepts & target):
            graph_links = [
                c for c in item["concepts"] if c in active_graph.nodes
            ]
            results.append({
                **item,
                "knowledge_graph_concepts": graph_links,
            })
    return results
