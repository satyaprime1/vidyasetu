"""Comprehensive tests for VidyaSetu Round 7 AI Trust, Reliability & Quality Engine."""

from __future__ import annotations

import unittest

from ai import (
    ProviderReliabilityMonitor,
    TrustValidationPipeline,
    check_marking_consistency,
    detect_ai_regressions,
    detect_unsupported_claims,
    evaluate_subjective_answer,
    evaluate_telugu_english_quality,
    recover_structured_json,
    run_round7_benchmarks,
    verify_evidence_grounding,
)


class TestRound7TrustAndQuality(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = TrustValidationPipeline()
        self.sources = [
            {
                "lesson_id": "PHY_ELEC",
                "section_id": "S1",
                "title": "Electric Current",
                "content": "Electric current is the flow of electric charge through a closed circuit. It is measured in amperes.",
            }
        ]

    def test_valid_lesson_grounded_explanation_approved(self) -> None:
        res = self.pipeline.validate(
            student_input="What is electric current?",
            response_type="explanation",
            generated_payload={"response": "Electric current is the flow of electric charge through a closed circuit."},
            lesson_sources=self.sources,
            cited_references=[{"lesson_id": "PHY_ELEC", "section_id": "S1"}],
        )
        self.assertTrue(res["approved"])
        self.assertEqual(res["decision"], "approved")
        self.assertEqual(res["evidence"]["source_classification"], "lesson_grounded")

    def test_fabricated_reference_triggers_safe_fallback(self) -> None:
        res = self.pipeline.validate(
            student_input="What is electric current?",
            response_type="explanation",
            generated_payload={"response": "Electric current is the flow of electric charge."},
            lesson_sources=self.sources,
            cited_references=[{"lesson_id": "FAKE_LESSON", "section_id": "S99"}],
        )
        self.assertFalse(res["approved"])
        self.assertEqual(res["decision"], "safe_fallback_fabricated_citation")
        self.assertIsNotNone(res["safe_fallback"])

    def test_unsupported_numeric_claims_and_conflicting_sources_detected(self) -> None:
        claims = detect_unsupported_claims(
            "Electric current travels at 999 meters per second.",
            ["Electric current is the flow of electric charge in a closed circuit."],
        )
        self.assertTrue(claims["has_unsupported_claims"])

        conflict_sources = [
            {"lesson_id": "L1", "section_id": "S1", "content": "Sound cannot travel through a vacuum."},
            {"lesson_id": "L2", "section_id": "S1", "content": "Sound travels through a vacuum easily."},
        ]
        ev = verify_evidence_grounding("Sound travels through a vacuum.", conflict_sources)
        self.assertTrue(ev["conflicting_sources"])

    def test_marking_consistency_and_extended_subjective_evaluator(self) -> None:
        bad = check_marking_consistency(
            marks_awarded=2.0,
            max_marks=2.0,
            explanation="Needs improvement. Missing key concepts.",
            concept_coverage=0.25,
        )
        self.assertFalse(bad["consistent"])

        # Numeric + missing-step + partial-mark check
        num_eval = evaluate_subjective_answer(
            question="Calculate pressure for 20 N force on 4 m^2 area.",
            student_answer="Pressure = Force / Area = 5 Pa",
            expected_numeric=5.0,
            required_steps=["Force / Area", "5 Pa"],
            max_marks=2.0,
        )
        self.assertEqual(num_eval["marks_awarded"], 2.0)
        self.assertTrue(num_eval["numeric_matched"])
        self.assertEqual(num_eval["missing_steps"], [])

        # Alternative answer check
        alt_eval = evaluate_subjective_answer(
            question="Define electric current.",
            student_answer="Rate of flow of charge",
            alternative_answers=["rate of flow of charge"],
            max_marks=2.0,
        )
        self.assertEqual(alt_eval["marks_awarded"], 2.0)

        # Low-confidence OCR triggers human review
        low_ocr = evaluate_subjective_answer(
            question="Define electric current.",
            student_answer="flow of charge",
            key_concepts=["flow of electric charge", "closed circuit"],
            max_marks=2.0,
            input_mode="ocr_text",
            ocr_confidence=0.45,
        )
        self.assertTrue(low_ocr["human_review"]["needs_human_review"])
        self.assertEqual(low_ocr["human_review"]["review_record"]["identified_issue"], "low_ocr_confidence")

    def test_provider_monitor_timeout_ratelimit_dedup_offline_and_json_recovery(self) -> None:
        mon = ProviderReliabilityMonitor()
        # Offline mode never calls provider
        off = mon.execute("q1", lambda: (_ for _ in ()).throw(AssertionError("Must not call")), offline_mode=True, offline_fallback="local")
        self.assertFalse(off["provider_called"])
        self.assertEqual(off["source"], "offline_fallback")

        # Deduplication
        calls = {"n": 0}
        def _ok():
            calls["n"] += 1
            return {"text": "ok", "tokens_used": 25}
        r1 = mon.execute("same_prompt", _ok)
        r2 = mon.execute("same_prompt", _ok)
        self.assertTrue(r1["provider_called"])
        self.assertFalse(r2["provider_called"])
        self.assertTrue(r2["deduplicated"])
        self.assertEqual(calls["n"], 1)

        # Timeout & Rate limit
        to = mon.execute("t1", lambda: (_ for _ in ()).throw(TimeoutError("timed out")), offline_fallback="safe")
        self.assertEqual(to["error_code"], "PROVIDER_TIMEOUT")
        rl = mon.execute("r1", lambda: (_ for _ in ()).throw(RuntimeError("429 rate limit exceeded")), offline_fallback="safe")
        self.assertEqual(rl["error_code"], "RATE_LIMIT")

        # Structured JSON recovery
        rec = recover_structured_json('Here is the output:\n```json\n{"ok": true, "score": 2,}\n```')
        self.assertTrue(rec["ok"])
        self.assertEqual(rec["data"]["score"], 2)

    def test_multilingual_validation_and_regression_benchmarks(self) -> None:
        te_pass = evaluate_telugu_english_quality(
            "విద్యుత్ ప్రవాహం అంటే వలయంలో విద్యుత్ ఆవేశం ప్రవహించడం (5 A).",
            expected_language="te",
            expected_terms=["విద్యుత్ ప్రవాహం"],
            source_numbers=["5"],
        )
        self.assertTrue(te_pass["passed"])

        te_fail = evaluate_telugu_english_quality(
            "Electric current is 5 A.",
            expected_language="te",
        )
        self.assertFalse(te_fail["passed"])

        bench = run_round7_benchmarks()
        self.assertEqual(bench["answer_evaluation_exact_agreement"], 1.0)
        self.assertTrue(bench["trust_gate_passed"])
        self.assertTrue(bench["multilingual_telugu_passed"])

        reg = detect_ai_regressions(bench, bench)
        self.assertFalse(reg["regression_detected"])


if __name__ == "__main__":
    unittest.main()
