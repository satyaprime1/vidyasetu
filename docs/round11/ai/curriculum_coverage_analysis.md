# Curriculum Coverage Analysis

Implemented in `ai/curriculum_intelligence/coverage_analyzer.py`:
- Classifies outcomes into `FULLY_COVERED`, `PARTIALLY_COVERED`, `NOT_COVERED`, `MISALIGNED`, `DUPLICATED`, `INSUFFICIENT_EVIDENCE`.
- Computes an evidence-based `priority_score` and `priority_rationale` from gap severity, outcome importance, downstream `ConceptGraph` dependents, practical gaps, and assessment gaps.
