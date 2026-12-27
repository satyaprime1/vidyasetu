"""Aggregate learning pattern discovery with correlation-vs-causation guard."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.learning_patterns.privacy_validator import validate_cohort_privacy


def discover_cohort_learning_patterns(
    records: list[dict[str, Any]] | None,
    *,
    min_cohort_size: int = 5,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Identify validated aggregate patterns without exposing individual students."""
    privacy = validate_cohort_privacy(records, min_cohort_size=min_cohort_size)
    if not privacy["approved"]:
        return {
            "ok": False,
            "status": privacy["status"],
            "cohort_size": privacy["cohort_size"],
            "patterns": [],
            "reason": privacy["reason"],
        }

    active_graph = graph or build_class8_curriculum_graph()
    by_topic: dict[str, list[float]] = defaultdict(list)
    misconceptions: dict[str, Counter[str]] = defaultdict(Counter)
    revision_counts: Counter[str] = Counter()

    for row in privacy["sanitized_records"]:
        topic = row["topic"]
        if row["score"] is not None and row["total"]:
            acc = max(0.0, min(1.0, float(row["score"]) / float(row["total"])))
            by_topic[topic].append(acc)
        if row.get("misconception"):
            misconceptions[topic][str(row["misconception"])] += 1
        if row.get("revision_needed"):
            revision_counts[topic] += 1

    patterns: list[dict[str, Any]] = []
    for topic, accs in sorted(by_topic.items()):
        if len(accs) < 2:
            continue
        mean_acc = sum(accs) / len(accs)
        error_rate = 1.0 - mean_acc
        prereqs = active_graph.get_prerequisites(topic) if topic in active_graph.nodes else []
        top_misc = [m for m, _ in misconceptions[topic].most_common(2)]

        if error_rate >= 0.30 or top_misc:
            patterns.append({
                "topic": topic,
                "sample_count": len(accs),
                "mean_accuracy_percent": round(mean_acc * 100.0, 1),
                "error_rate_percent": round(error_rate * 100.0, 1),
                "common_misconceptions": top_misc,
                "related_prerequisites": prereqs,
                "revision_flagged_count": revision_counts[topic],
                "suggested_content_improvement": (
                    f"Add worked examples and prerequisite recap ({', '.join(prereqs)}) for {topic}."
                    if prereqs
                    else f"Add step-by-step practice examples for {topic}."
                ),
                "observational_correlation_only": True,
            })

    return {
        "ok": True,
        "status": "patterns_discovered",
        "cohort_size": privacy["cohort_size"],
        "individual_records_exposed": False,
        "patterns": patterns,
        "disclaimer": "Patterns reflect aggregate observational correlations, not causal proof.",
    }
