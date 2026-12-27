"""Privacy-preserving balanced peer matching using complementary competencies."""

from __future__ import annotations

from typing import Any


def form_balanced_learning_groups(
    student_records: list[dict[str, Any]],
    *,
    target_topic: str,
    group_size: int = 2,
) -> dict[str, Any]:
    """Form balanced learning groups without exposing private profiles or permanent labels."""
    eligible = [
        r for r in (student_records or [])
        if r.get("student_id") and r.get("authorized_for_group_matching", True)
    ]
    if len(eligible) < max(2, group_size):
        return {
            "status": "insufficient_participants",
            "target_topic": target_topic,
            "groups": [],
            "reason": "At least 2 authorized students are required to form a collaborative group.",
        }

    # Score complementary breadth: count distinct proficient competencies without labelling students
    def _strength_set(rec: dict[str, Any]) -> set[str]:
        return {
            p["competency_id"]
            for p in rec.get("competency_profiles", [])
            if p.get("proficiency") in ("proficient", "exemplary")
        }

    remaining = list(eligible)
    groups: list[dict[str, Any]] = []
    roles = ("Concept Explainer", "Experiment & Application Lead", "Evidence Reviewer")

    while len(remaining) >= 2:
        anchor = remaining.pop(0)
        anchor_strengths = _strength_set(anchor)
        # Pick peer maximizing complementary (non-overlapping) competencies
        best_idx = 0
        best_gain = -1
        for idx, cand in enumerate(remaining):
            gain = len(_strength_set(cand) - anchor_strengths)
            if gain > best_gain:
                best_gain = gain
                best_idx = idx
        peer = remaining.pop(best_idx)
        members = [anchor, peer]
        if group_size >= 3 and remaining:
            members.append(remaining.pop(0))

        assigned = [
            {
                "student_id": m["student_id"],
                "assigned_role": roles[i % len(roles)],
            }
            for i, m in enumerate(members)
        ]
        combined_strengths = sorted(set().union(*(_strength_set(m) for m in members)))
        groups.append({
            "group_id": f"grp_{len(groups) + 1}",
            "target_topic": target_topic,
            "members": assigned,
            "complementary_competency_coverage": combined_strengths,
            "private_profiles_exposed": False,
        })

    return {
        "status": "groups_formed",
        "target_topic": target_topic,
        "groups": groups,
        "unassigned_count": len(remaining),
    }
