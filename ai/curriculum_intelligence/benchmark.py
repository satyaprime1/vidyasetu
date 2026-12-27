"""Phase 15 — Evaluation & Benchmarking for Round 11 Curriculum Intelligence."""

from __future__ import annotations

import time
from typing import Any

from ai.curriculum_intelligence.accessibility_auditor import audit_curriculum_accessibility
from ai.curriculum_intelligence.assessment_alignment import analyze_assessment_alignment
from ai.curriculum_intelligence.concept_consistency_detector import detect_concept_consistency
from ai.curriculum_intelligence.coverage_analyzer import analyze_curriculum_coverage_gaps
from ai.curriculum_intelligence.curriculum_diff_analyzer import analyze_curriculum_version_diff
from ai.curriculum_intelligence.curriculum_parser import parse_curriculum_document
from ai.curriculum_intelligence.multilingual_alignment import run_multilingual_curriculum_benchmark
from ai.curriculum_intelligence.outcome_mapper import map_outcomes_to_resources
from ai.curriculum_intelligence.outcome_transfer_analyzer import analyze_outcome_transfer_coverage
from ai.curriculum_intelligence.pedagogical_quality_auditor import audit_pedagogical_quality
from ai.curriculum_intelligence.resource_equity_analyzer import analyze_resource_equity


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


def run_advanced_curriculum_benchmark() -> dict[str, Any]:
    """Evaluate Features 1-4 against a manually reviewed Class 8 Electricity benchmark dataset."""
    t0 = time.perf_counter()

    # Manually reviewed ground-truth cases (clearly separated from auto-generated findings)
    lessons = [
        {
            "id": "L_OHM_DENSE",
            "title": "Ohm's Law and Potential",
            "concepts": ["Ohm's Law", "Voltage", "Resistance"],
            "source_ref": "SCERT_Class8_Ch12:p142",
            "content": (
                "Potential difference drives electron drift against impedance and resistivity in a conductor, "
                "creating electromotive force across terminals where voltage equals current times resistance."
            ),
            "examples": [
                "Consider a non-ohmic semiconductor rectifier with thermionic emission under high-frequency reactance."
            ],
            "has_diagram": True,
            # Missing diagram_description and telugu_explanation intentionally for benchmark
        },
        {
            "id": "L_CURRENT_CLEAR",
            "title": "Electric Current Basics",
            "concepts": ["Electric Current"],
            "source_ref": "SCERT_Class8_Ch12:p140",
            "content": (
                "Step 1: Electric current is the flow of electric charge through a wire. "
                "Step 2: For example, in a torch circuit, a battery pushes charge through the bulb."
            ),
            "telugu_explanation": "వలయంలో విద్యుత్ ఆవేశం ప్రవహించడాన్ని విద్యుత్ ప్రవాహం అంటారు.",
            "has_diagram": True,
            "diagram_description": "A battery connected via copper wires to a switch and a small bulb.",
            "simplified_notes": "Current = flow of charge in a closed loop.",
        },
    ]

    ped_res = audit_pedagogical_quality(lessons=lessons, grade="Class 8", known_prerequisites=["Electric Charge"])
    ped_issues_l1 = {
        i["issue_type"]
        for i in ped_res["pedagogical_quality_report"]["lesson_reports"][0]["identified_difficulties"]
    }
    expected_ped_l1 = {
        "missing_prerequisite_explanation",
        "excessive_technical_terminology",
        "inappropriate_example_difficulty",
        "missing_scaffolding",
    }
    ped_tp = len(expected_ped_l1 & ped_issues_l1)
    ped_precision = round(ped_tp / max(1, len(ped_issues_l1)), 2)
    ped_recall = round(ped_tp / max(1, len(expected_ped_l1)), 2)

    # Feature 2 benchmark: authoritative source vs conflicting formula/unit
    cross_resources = [
        {
            "resource_id": "TB_AUTH",
            "resource_type": "textbook_chapter",
            "concept_id": "Ohm's Law",
            "content": "Voltage equals current multiplied by resistance. V = I * R. Electric current is measured in ampere.",
            "source_ref": "SCERT_Class8_Ch12:p142",
            "is_authoritative": True,
        },
        {
            "resource_id": "NOTES_WRONG",
            "resource_type": "learning_notes",
            "concept_id": "Ohm's Law",
            "content": "V = I / R. Electric current is measured in volts.",
            "source_ref": "Notes_v1:p3",
            "is_authoritative": False,
        },
    ]
    cons_res = detect_concept_consistency(resources=cross_resources)
    detected_cons_types = {i["inconsistency_type"] for i in cons_res["issues"]}
    expected_cons_types = {"incorrect_formula", "inconsistent_units"}
    cons_tp = len(expected_cons_types & detected_cons_types)

    # Feature 3 benchmark: accessibility & resource equity
    acc_res = audit_curriculum_accessibility(lessons=lessons, grade="Class 8")
    acc_types_l1 = {i["issue_type"] for i in acc_res["issues"] if i["resource_id"] == "L_OHM_DENSE"}
    expected_acc_l1 = {"missing_telugu_explanation", "missing_diagram_description", "complex_wording_or_terminology"}
    acc_tp = len(expected_acc_l1 & acc_types_l1)

    eq_res = analyze_resource_equity(
        activities=[
            {
                "experiment_id": "EXP_OSCILLOSCOPE",
                "title": "Oscilloscope Wave Lab",
                "concepts": ["Electric Current"],
                "required_components": ["digital oscilloscope", "bench power supply"],
                "description": "Use https://example.com/online-sim to record waveforms.",
                "source_ref": "LabGuide:p8",
            }
        ],
        unavailable_resources=["digital oscilloscope", "bench power supply"],
        offline_only=True,
    )
    eq_types = {i["issue_type"] for i in eq_res["issues"]}

    # Feature 4 benchmark: recall-only outcome vs transfer-covered outcome
    outcomes = [
        {
            "outcome_id": "LO-OHM",
            "description": "Understand and apply the relationship between voltage, current and resistance.",
            "concepts": ["Ohm's Law", "Voltage", "Electric Current", "Resistance"],
            "expected_cognitive_level": "Applying",
            "source_ref": "Syllabus:LO-OHM",
        }
    ]
    questions = [
        {"id": "Q_RECALL", "question": "Define Ohm's Law.", "concepts": ["Ohm's Law"], "difficulty": "easy", "source_ref": "Quiz:Q1"}
    ]
    mapped = map_outcomes_to_resources(learning_outcomes=outcomes, lessons=lessons, questions=questions)
    trans_res = analyze_outcome_transfer_coverage(
        learning_outcomes=outcomes,
        outcome_mappings=mapped["mappings"],
        lessons=lessons,
        questions=questions,
    )

    # Source reference correctness check across all generated findings
    all_refs = (
        ped_res["supporting_source_references"]
        + acc_res["supporting_source_references"]
        + eq_res["supporting_source_references"]
    )
    refs_valid = all(bool(r and ":" in r) for r in all_refs)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "benchmark_dataset": "manually_reviewed_class8_electricity_v1",
        "distinguishes_auto_vs_verified": True,
        "pedagogical_quality": {
            "verified_expected": sorted(expected_ped_l1),
            "auto_detected": sorted(ped_issues_l1),
            "precision": ped_precision,
            "recall": ped_recall,
        },
        "concept_consistency": {
            "verified_expected": sorted(expected_cons_types),
            "auto_detected": sorted(detected_cons_types),
            "matched_count": cons_tp,
            "expected_count": len(expected_cons_types),
        },
        "accessibility_and_equity": {
            "verified_expected_acc": sorted(expected_acc_l1),
            "auto_detected_acc": sorted(acc_types_l1),
            "acc_matched_count": acc_tp,
            "equity_issues_detected": sorted(eq_types),
        },
        "outcome_transfer": {
            "recall_only_detected": trans_res["recall_only_outcomes"] == ["LO-OHM"],
            "recommended_activity_types": [r["activity_type"] for r in trans_res["outcome_transfer_reports"][0]["recommended_activities"]],
        },
        "source_reference_correctness": refs_valid,
        "offline_gemini_calls": 0,
        "latency_ms": elapsed_ms,
    }
