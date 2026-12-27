"""Multi-stage AI Trust & Validation Pipeline."""

from __future__ import annotations

from typing import Any

from ai.trust_engine.claim_checker import detect_unsupported_claims
from ai.trust_engine.consistency_checker import check_response_consistency
from ai.trust_engine.evidence_verifier import verify_evidence_grounding
from ai.trust_engine.review_recommender import evaluate_review_need


class TrustValidationPipeline:
    """Validates AI outputs across input, retrieval, structure, evidence, consistency, and confidence."""

    def validate(
        self,
        *,
        student_input: str,
        response_type: str,
        generated_payload: dict[str, Any],
        lesson_sources: list[dict[str, Any]] | None = None,
        cited_references: list[dict[str, Any]] | None = None,
        ocr_confidence: float | None = None,
        input_mode: str = "text",
        rubric_ambiguous: bool = False,
    ) -> dict[str, Any]:
        """Run multi-stage trust validation and return approved response or safe fallback/review."""
        if not isinstance(student_input, str) or not student_input.strip():
            return {
                "decision": "rejected_invalid_input",
                "approved": False,
                "safe_fallback": "Please provide a non-empty question or answer.",
                "stages": {"input_valid": False},
            }

        consistency = check_response_consistency(response_type, generated_payload)
        response_text = str(
            generated_payload.get("response")
            or generated_payload.get("feedback")
            or generated_payload.get("question")
            or ""
        )

        evidence = verify_evidence_grounding(
            response_text,
            lesson_sources=lesson_sources,
            cited_references=cited_references,
        )
        ref_texts = [str(s.get("content", "")) for s in (lesson_sources or [])]
        claims = detect_unsupported_claims(response_text, ref_texts) if ref_texts else {
            "unsupported_claims": [],
            "claim_support_ratio": 0.5,
            "has_unsupported_claims": False,
        }

        # Confidence estimation grounded in evidence, claims, and consistency
        base_conf = float(evidence.get("grounding_score") or 0.4)
        if not consistency["consistent"]:
            base_conf = min(base_conf, 0.35)
        if evidence["fabricated_references"]:
            base_conf = min(base_conf, 0.20)
        if evidence["conflicting_sources"]:
            base_conf = min(base_conf, 0.40)
        if claims["has_unsupported_claims"] and ref_texts:
            base_conf = min(base_conf, max(0.30, claims["claim_support_ratio"]))
        if ocr_confidence is not None:
            base_conf = min(base_conf, ocr_confidence)

        review = evaluate_review_need(
            question=student_input,
            student_answer=str(generated_payload.get("student_answer") or response_text),
            proposed_evaluation=generated_payload,
            confidence=base_conf,
            input_mode=input_mode,
            ocr_confidence=ocr_confidence,
            rubric_ambiguous=rubric_ambiguous,
            sources_conflicting=evidence["conflicting_sources"],
            stages_disagree=not consistency["consistent"],
            insufficient_evidence=(evidence["grounding_status"] == "insufficient_evidence" and response_type == "explanation"),
        )

        if evidence["fabricated_references"]:
            decision = "safe_fallback_fabricated_citation"
            approved = False
            fallback = "A cited lesson reference could not be verified. Please refer to downloaded lesson materials."
        elif not consistency["consistent"]:
            decision = "human_review_required"
            approved = False
            fallback = "Automated check detected an internal inconsistency; flagged for teacher review."
        elif review["needs_human_review"] and response_type == "marking":
            decision = "human_review_required"
            approved = False
            fallback = "Marking result has low confidence or uncertain input; recommended for human review."
        else:
            decision = "approved"
            approved = True
            fallback = None

        return {
            "decision": decision,
            "approved": approved,
            "confidence": round(base_conf, 3),
            "safe_fallback": fallback,
            "consistency": consistency,
            "evidence": evidence,
            "claims": claims,
            "review": review,
        }
