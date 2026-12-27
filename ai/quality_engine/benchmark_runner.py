"""Manually reviewed benchmark suite for Round 7 AI Trust & Quality evaluation."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.question_paper_parser import parse_question_paper
from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer
from ai.quality_engine.multilingual_quality import evaluate_telugu_english_quality
from ai.trust_engine.pipeline import TrustValidationPipeline


def run_round7_benchmarks() -> dict[str, Any]:
    """Run deterministic benchmarks across answer marking, parsing, trust, and Telugu/English."""
    # 1. Answer evaluation benchmark (reviewed reference marks)
    ans_cases = [
        {
            "question": "What is electric current?",
            "student_answer": "Electric current is the flow of electric charge in a closed circuit.",
            "key_concepts": ["flow of electric charge", "closed circuit"],
            "max_marks": 2.0,
            "expected_marks": 2.0,
        },
        {
            "question": "What is electric current?",
            "student_answer": "It is the flow of electric charge.",
            "key_concepts": ["flow of electric charge", "closed circuit"],
            "max_marks": 2.0,
            "expected_marks": 1.0,
        },
        {
            "question": "Calculate pressure for 20 N on 4 m^2.",
            "student_answer": "Pressure = 5 Pa",
            "expected_numeric": 5.0,
            "max_marks": 2.0,
            "expected_marks": 2.0,
        },
    ]
    ans_exact = 0
    for c in ans_cases:
        res = evaluate_subjective_answer(
            question=c["question"],
            student_answer=c["student_answer"],
            key_concepts=c.get("key_concepts"),
            expected_numeric=c.get("expected_numeric"),
            max_marks=c["max_marks"],
        )
        if res["marks_awarded"] == c["expected_marks"]:
            ans_exact += 1

    # 2. Question paper extraction benchmark
    paper = "1. Define photosynthesis. (1 mark)\n2. Calculate pressure for 20 N on 4 m^2. [4M]"
    parsed = parse_question_paper(paper)
    paper_ok = (
        parsed["question_count"] == 2
        and parsed["total_marks"] == 5
        and parsed["questions"][0]["topic"] == "Photosynthesis"
        and parsed["questions"][1]["topic"] == "Force and Pressure"
    )

    # 3. Trust pipeline benchmark (rejects fabricated citation, approves grounded answer)
    pipeline = TrustValidationPipeline()
    grounded = pipeline.validate(
        student_input="What is electric current?",
        response_type="explanation",
        generated_payload={"response": "Electric current is the flow of electric charge in a circuit."},
        lesson_sources=[{"lesson_id": "PHY_ELEC", "section_id": "S1", "content": "Electric current is the flow of electric charge in a closed circuit."}],
        cited_references=[{"lesson_id": "PHY_ELEC", "section_id": "S1"}],
    )
    fabricated = pipeline.validate(
        student_input="What is electric current?",
        response_type="explanation",
        generated_payload={"response": "Electric current is the flow of electric charge."},
        lesson_sources=[{"lesson_id": "PHY_ELEC", "section_id": "S1", "content": "Electric current is the flow of electric charge."}],
        cited_references=[{"lesson_id": "FAKE_999", "section_id": "S9"}],
    )
    trust_ok = grounded["approved"] and (not fabricated["approved"]) and fabricated["decision"] == "safe_fallback_fabricated_citation"

    # 4. Multilingual Telugu & English benchmark
    te_ok = evaluate_telugu_english_quality(
        "విద్యుత్ ప్రవాహం అంటే వలయంలో విద్యుత్ ఆవేశం ప్రవహించడం (5 A).",
        expected_language="te",
        expected_terms=["విద్యుత్ ప్రవాహం"],
        source_numbers=["5"],
    )["passed"]

    return {
        "benchmark_type": "manually_reviewed_synthetic_reference",
        "answer_evaluation_exact_agreement": round(ans_exact / len(ans_cases), 3),
        "question_paper_extraction_passed": paper_ok,
        "trust_gate_passed": trust_ok,
        "multilingual_telugu_passed": te_ok,
    }
