"""Measurable project milestone manager requiring verified understanding."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer

PROJECT_MILESTONES: tuple[dict[str, Any], ...] = (
    {
        "stage_id": "understand_problem",
        "title": "1. Understand the problem",
        "criteria": "State what the project aims to demonstrate in your own words.",
        "verification_question": "What real-world problem or concept does this project demonstrate?",
        "key_concepts": ["circuit", "current", "demonstrate"],
    },
    {
        "stage_id": "study_concept",
        "title": "2. Study the required concept",
        "criteria": "Explain the core science/math rule behind the project.",
        "verification_question": "Explain the main scientific principle behind how your model works.",
        "key_concepts": ["charge", "flow", "closed"],
    },
    {
        "stage_id": "prepare_resources",
        "title": "3. Prepare resources",
        "criteria": "List safe components and confirm no mains AC power is used.",
        "verification_question": "Which safe battery/components are you using, and why?",
        "key_concepts": ["battery", "safe", "resistor"],
    },
    {
        "stage_id": "design_solution",
        "title": "4. Design the solution",
        "criteria": "Describe how components connect in sequence.",
        "verification_question": "How will you connect the battery, switch, resistor, and load?",
        "key_concepts": ["series", "switch", "connect"],
    },
    {
        "stage_id": "implement_project",
        "title": "5. Implement the project",
        "criteria": "Confirm safe assembly and check polarity/connections.",
        "verification_question": "What did you check while assembling the circuit or model?",
        "key_concepts": ["positive", "negative", "connection"],
    },
    {
        "stage_id": "test_output",
        "title": "6. Test the output",
        "criteria": "Report observed test behaviour and any troubleshooting steps.",
        "verification_question": "What happened when you tested the project, and did you fix any issues?",
        "key_concepts": ["test", "output", "observe"],
    },
    {
        "stage_id": "explain_result",
        "title": "7. Explain the result",
        "criteria": "Connect observed output back to the textbook concept.",
        "verification_question": "Why did your project produce this result based on the lesson?",
        "key_concepts": ["current", "closed circuit", "flow"],
    },
)


def verify_milestone_completion(
    stage_id: str,
    student_explanation: str | None,
    *,
    custom_key_concepts: list[str] | None = None,
) -> dict[str, Any]:
    """Verify milestone completion through student explanation rather than button clicks."""
    stage = next((m for m in PROJECT_MILESTONES if m["stage_id"] == stage_id), None)
    if stage is None:
        return {"completed": False, "error": f"Unknown milestone stage '{stage_id}'."}

    if not student_explanation or not student_explanation.strip():
        return {
            "stage_id": stage_id,
            "completed": False,
            "verification_question": stage["verification_question"],
            "guidance": "Milestone cannot be marked complete without explaining your work.",
        }

    concepts = custom_key_concepts or stage["key_concepts"]
    eval_res = evaluate_subjective_answer(
        question=stage["verification_question"],
        student_answer=student_explanation,
        key_concepts=concepts,
        max_marks=2.0,
    )
    passed = float(eval_res.get("concept_coverage") or 0.0) >= 0.50
    verification_status = (
        "ai_verified"
        if passed
        else ("evidence_supported" if eval_res.get("matched_concepts") else "student_reported")
    )

    return {
        "stage_id": stage_id,
        "title": stage["title"],
        "completed": passed,
        "verification_status": verification_status,
        "physical_build_claimed": False,
        "concept_coverage": eval_res.get("concept_coverage"),
        "missing_concepts": eval_res.get("missing_concepts", []),
        "guidance": (
            "Milestone verified! Proceed to the next stage."
            if passed
            else f"Please clarify: {', '.join(eval_res.get('missing_concepts', []))}"
        ),
    }
