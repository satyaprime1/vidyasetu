"""Collaborative task generator aligned to assigned group roles."""

from __future__ import annotations

from typing import Any


def generate_collaborative_task(
    *,
    topic: str,
    members: list[dict[str, str]],
    language: str = "en",
) -> dict[str, Any]:
    """Generate a structured collaborative task for a peer learning group."""
    is_te = language.lower() == "te"
    role_prompts = {
        "Concept Explainer": (
            f"{topic} యొక్క ముఖ్య సూత్రాన్ని మీ మాటల్లో వివరించండి."
            if is_te
            else f"Explain the core scientific principle behind {topic} in simple words."
        ),
        "Experiment & Application Lead": (
            f"{topic} కు సంబంధించిన ఒక సురక్షితమైన ఉదాహరణ లేదా ప్రయోగాన్ని సూచించండి."
            if is_te
            else f"Propose one safe real-world example or low-voltage experiment for {topic}."
        ),
        "Evidence Reviewer": (
            f"సమూహం ఇచ్చిన సమాధానంలో ఏవైనా లోపాలు ఉన్నాయో తనిఖీ చేయండి."
            if is_te
            else f"Check the group's reasoning against lesson facts and identify missing steps."
        ),
    }

    subtasks = [
        {
            "student_id": m["student_id"],
            "role": m["assigned_role"],
            "prompt": role_prompts.get(m["assigned_role"], f"Contribute one insight on {topic}."),
        }
        for m in members
    ]

    return {
        "topic": topic,
        "language": language,
        "shared_objective": f"Collaboratively explain and apply {topic} with verified evidence.",
        "member_subtasks": subtasks,
    }
