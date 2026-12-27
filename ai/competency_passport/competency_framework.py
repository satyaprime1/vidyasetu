"""Measurable Class 8 competency framework across multimodal AI evidence."""

from __future__ import annotations

from typing import Any

COMPETENCY_DEFINITIONS: dict[str, dict[str, Any]] = {
    "conceptual_understanding": {
        "name": "Conceptual Understanding",
        "description": "Demonstrates accurate understanding of core science and math concepts across quizzes and retention checks.",
        "accepted_sources": ("quiz", "retention", "subjective"),
        "min_evidence_count": 2,
    },
    "scientific_inquiry": {
        "name": "Scientific Inquiry & Prediction",
        "description": "Forms accurate predictions and draws evidence-based conclusions from virtual experiments.",
        "accepted_sources": ("virtual_lab", "what_if"),
        "min_evidence_count": 2,
    },
    "practical_application": {
        "name": "Practical & Project Application",
        "description": "Applies concepts to safe hands-on projects with verified milestones and troubleshooting.",
        "accepted_sources": ("project_milestone", "project_evaluation"),
        "min_evidence_count": 2,
    },
    "communication_and_teach_back": {
        "name": "Explanation & Teach-Back Communication",
        "description": "Explains concepts clearly in Telugu or English during oral viva and teach-back.",
        "accepted_sources": ("oral_viva", "teach_back"),
        "min_evidence_count": 1,
    },
    "analytical_problem_solving": {
        "name": "Analytical & Numerical Problem Solving",
        "description": "Solves numerical, formula, and application problems accurately in assessments.",
        "accepted_sources": ("numerical_eval", "mock_exam"),
        "min_evidence_count": 1,
    },
}

PROFICIENCY_LEVELS = (
    "insufficient_evidence",
    "emerging",
    "developing",
    "proficient",
    "exemplary",
)
