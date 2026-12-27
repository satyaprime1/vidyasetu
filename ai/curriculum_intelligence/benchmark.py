"""Phase 15 — Evaluation & Benchmarking for Round 11 Curriculum Intelligence."""

from __future__ import annotations

import time
from typing import Any

from ai.curriculum_intelligence.assessment_alignment import analyze_assessment_alignment
from ai.curriculum_intelligence.coverage_analyzer import analyze_curriculum_coverage_gaps
from ai.curriculum_intelligence.curriculum_diff_analyzer import analyze_curriculum_version_diff
from ai.curriculum_intelligence.curriculum_parser import parse_curriculum_document
from ai.curriculum_intelligence.multilingual_alignment import run_multilingual_curriculum_benchmark
from ai.curriculum_intelligence.outcome_mapper import map_outcomes_to_resources


def run_curriculum_benchmark() -> dict[str, Any]:
    """Evaluate extraction, mapping precision/recall, coverage, assessment alignment, diff, and latency."""
    # Manually reviewed reference syllabus & expected resource mappings (labelled synthetic test set)
    syllabus = {
        "subject": "Science",
        "grade": "Class 8",
        "academic_year": "2026-2027",
        "chapters": [
            {
                "chapter": "Electricity",
                "page": 10,
                "learning_outcomes": [
                    {
                        "outcome_id": "LO-1",
                        "description": "Understand electric current and voltage relationship.",
                        "concepts": ["Electric Current", "Voltage"],
                        "expected_cognitive_level": "Applying",
                        "practical_required": True,
                    },
                    {
                        "outcome_id": "LO-2",
                        "description": "Explain electrical resistance.",
                        "concepts": ["Resistance"],
                        "expected_cognitive_level": "Understanding",
                    },
                ],
            }
        ],
    }
    lessons = [
        {"id": "L_ELEC", "title": "Current and Voltage", "concepts": ["Electric Current", "Voltage"]},
        {"id": "L_RES", "title": "Electrical Resistance", "concepts": ["Resistance"]},
        {"id": "L_BIO", "title": "Plant Cell", "concepts": ["Cell Structure"]},
    ]
    questions = [
        {"id": "Q1", "question": "Define electric current.", "concepts": ["Electric Current"], "difficulty": "easy"},
    ]

    t0 = time.perf_counter()
    parsed = parse_curriculum_document(syllabus, source_name="bench_syllabus", version="v1")
    mapped = map_outcomes_to_resources(
        learning_outcomes=parsed["learning_outcomes"],
        lessons=lessons,
        questions=questions,
    )
    cov = analyze_curriculum_coverage_gaps(
        learning_outcomes=parsed["learning_outcomes"],
        outcome_mappings=mapped["mappings"],
    )
    align = analyze_assessment_alignment(
        learning_outcomes=parsed["learning_outcomes"],
        outcome_mappings=mapped["mappings"],
        questions=questions,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    # Mapping precision & recall against expected pairs
    expected_pairs = {("LO-1", "L_ELEC"), ("LO-2", "L_RES")}
    predicted_pairs = {
        (m["outcome_id"], l["resource_id"])
        for m in mapped["mappings"]
        for l in m["lessons"]
    }
    tp = len(expected_pairs & predicted_pairs)
    precision = round(tp / max(1, len(predicted_pairs)), 2)
    recall = round(tp / max(1, len(expected_pairs)), 2)

    # Large-document processing check (200 outcomes)
    large_text = "\n".join(
        ["Class 8 Science 2026-2027", "[Page 1]", "Chapter 1: Mega Syllabus"]
        + [f"{i}. Understand concept item {i} in electricity." for i in range(1, 201)]
    )
    t_lg0 = time.perf_counter()
    large_parsed = parse_curriculum_document(large_text, source_name="large_doc")
    large_ms = round((time.perf_counter() - t_lg0) * 1000.0, 3)

    ml_bench = run_multilingual_curriculum_benchmark()

    # Version diff check
    new_syl = parse_curriculum_document(
        {
            "subject": "Science",
            "chapters": [
                {
                    "chapter": "Electricity",
                    "learning_outcomes": [
                        {"outcome_id": "LO-1", "description": "Apply Ohm's Law.", "concepts": ["Electric Current", "Voltage", "Resistance"]}
                    ],
                }
            ],
        },
        version="v2",
    )
    diff = analyze_curriculum_version_diff(
        old_curriculum=parsed,
        new_curriculum=new_syl,
        existing_mappings=mapped["mappings"],
    )

    return {
        "extraction_ok": parsed["ok"] and parsed["academic_year"] == "2026-2027",
        "mapping_precision": precision,
        "mapping_recall": recall,
        "coverage_prioritized_top": cov["outcome_reports"][0]["outcome_id"],
        "memorisation_gap_detected": len(align["memorisation_only_alerts"]) == 1,
        "multilingual_benchmark_accuracy": ml_bench["benchmark_accuracy"],
        "diff_affected_lessons": diff["impact_report"]["affected_lessons"],
        "pipeline_latency_ms": elapsed_ms,
        "large_doc_200_outcomes_ok": large_parsed["ok"] and len(large_parsed["learning_outcomes"]) == 200,
        "large_doc_latency_ms": large_ms,
        "gemini_calls": 0,
    }
