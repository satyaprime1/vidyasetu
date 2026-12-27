"""Evidence-based Predictive Learning Gap Engine with prerequisite propagation."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph


def predict_learning_gaps(
    *,
    concept_graph: ConceptGraph,
    topic_profiles: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Predict concept difficulty risks using direct mastery + prerequisite performance.

    Avoids unfair high-risk predictions for new students with insufficient data.
    """

    profile_map = {tp["topic"]: tp for tp in topic_profiles if isinstance(tp, dict) and tp.get("topic")}
    predictions: list[dict[str, Any]] = []

    for cid, node in concept_graph.nodes.items():
        direct = profile_map.get(cid)
        prereqs = concept_graph.get_prerequisites(cid)

        weak_prereqs: list[str] = []
        prereq_evidence: list[str] = []
        for pre in prereqs:
            pre_prof = profile_map.get(pre)
            if pre_prof and pre_prof.get("status") == "needs_revision":
                weak_prereqs.append(pre)
                prereq_evidence.append(f"Prerequisite '{pre}' needs revision ({pre_prof.get('accuracy_percent')}%).")

        # Direct evidence check
        direct_attempts = int(direct.get("attempts", 0)) if direct else 0
        direct_acc = direct.get("accuracy_percent") if direct else None
        direct_status = direct.get("status") if direct else "not_started"

        if direct_attempts == 0 and not weak_prereqs:
            predictions.append(
                {
                    "concept": cid,
                    "risk_level": "insufficient_data",
                    "risk_score": 0.0,
                    "confidence": "low",
                    "weak_prerequisites": [],
                    "supporting_evidence": ["No recorded attempts or weak prerequisites for this concept yet."],
                }
            )
            continue

        risk_score = 0.0
        evidence: list[str] = []

        if direct_status == "needs_revision" and direct_attempts >= 2:
            risk_score += 0.65
            evidence.append(f"Direct quiz accuracy is {direct_acc}% across {direct_attempts} attempts.")
        elif direct_status == "developing":
            risk_score += 0.35
            evidence.append(f"Developing mastery ({direct_acc}% across {direct_attempts} attempts).")
        elif direct_status == "mastered":
            risk_score += 0.05
            evidence.append(f"Already mastered ({direct_acc}% across {direct_attempts} attempts).")

        if weak_prereqs:
            risk_score += 0.35
            evidence.extend(prereq_evidence)

        risk_score = round(min(1.0, risk_score), 2)
        if risk_score >= 0.6:
            risk_level = "high"
        elif risk_score >= 0.3:
            risk_level = "medium"
        else:
            risk_level = "low"

        total_signals = direct_attempts + sum(
            int(profile_map[p].get("attempts", 0)) for p in weak_prereqs if p in profile_map
        )
        confidence = "high" if total_signals >= 4 else ("moderate" if total_signals >= 2 else "low")

        predictions.append(
            {
                "concept": cid,
                "risk_level": risk_level,
                "risk_score": risk_score,
                "confidence": confidence,
                "weak_prerequisites": weak_prereqs,
                "supporting_evidence": evidence,
            }
        )

    predictions.sort(key=lambda p: p["risk_score"], reverse=True)
    return predictions
