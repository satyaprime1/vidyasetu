# Cross-Resource Concept Consistency & Drift (`concept_consistency_detector.py`, `concept_drift_analyzer.py`)

## Purpose
Detects contradictory or drifting educational content across textbook chapters, learning notes, Telugu/English explanations, concept diagrams, audio narration scripts, assessment questions, project guides, virtual experiments, and previous curriculum versions.

## Authoritative Source Policy
- **Never uses majority vote** (`majority_vote_used=False`).
- Compares non-authoritative resources against explicitly marked authoritative/official sources (`is_authoritative=True` or `is_official=True`).
- If no authoritative source is supplied, flags `authority_status="unresolved_no_authoritative_source"` with lower confidence and an explicit `uncertainty_reason` requiring human review.
- **Never automatically overwrites resources** (`auto_overwritten=False`).

## Reused Components
- `verify_evidence_grounding` (`ai/trust_engine/evidence_verifier.py`)
- `detect_unsupported_claims` (`ai/trust_engine/claim_checker.py`)
- `evaluate_telugu_english_quality`, `CURATED_TELUGU_SCIENCE_TERMS` (`ai/quality_engine/multilingual_quality.py`)
- `_CONTRADICTION_PAIRS` (`ai/curriculum_intelligence/content_consistency_auditor.py`)

## Detected Issues
`incorrect_formula`, `conflicting_formulas`, `inconsistent_units`, `contradictory_definitions`, `different_technical_terminology`, `outdated_information`, `inconsistent_learning_outcome_description`.
