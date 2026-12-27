# Evidence Grounding

See `ai/trust_engine/evidence_verifier.py` (`verify_evidence_grounding`) and `ai/trust_engine/claim_checker.py` (`detect_unsupported_claims`).
- Preserves `lesson_id` and `section_id` citations.
- Rejects fabricated `lesson_id`/`section_id` references via `safe_fallback_fabricated_citation`.
- Distinguishes `lesson_grounded` responses from `general_educational_knowledge`.
