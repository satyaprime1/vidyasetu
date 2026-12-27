# Concept Consistency Engine (`concept_consistency_detector.py`, `content_consistency_auditor.py`)

See also [`concept_consistency_and_drift.md`](file:///c:/Users/yadav/Downloads/vidyasetu/docs/round11/ai/concept_consistency_and_drift.md).

- Cross-resource detector (`detect_concept_consistency`) compares definitions, formulas, units, terminology, examples, and learning outcome descriptions across all 10 resource types.
- Uses authoritative sources (`is_authoritative=True`) rather than majority voting (`majority_vote_used=False`, `auto_overwritten=False`).
- Integrates with `verify_evidence_grounding`, `detect_unsupported_claims`, and `evaluate_telugu_english_quality`.
