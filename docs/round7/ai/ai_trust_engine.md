# AI Trust Engine (`ai/trust_engine/`)

- `evidence_verifier.py`: `verify_evidence_grounding()` checks lesson/section overlap, classifies `lesson_grounded` vs. `general_educational_knowledge`, detects `conflicting_sources`, and rejects fabricated citations (`fabricated_reference_detected`).
- `claim_checker.py`: `detect_unsupported_claims()` flags numeric or content claims absent from reference texts.
- `consistency_checker.py`: `check_marking_consistency()` and `check_response_consistency()` enforce type-specific rules for `explanation`, `question`, `marking`, `prediction`, and `recommendation`.
- `review_recommender.py`: `evaluate_review_need()` generates structured human-review records.
- `pipeline.py`: `TrustValidationPipeline` orchestrates the multi-stage validation workflow.
