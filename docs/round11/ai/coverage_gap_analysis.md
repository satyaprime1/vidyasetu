# Coverage Gap Analysis

Implemented in `ai/curriculum_intelligence/coverage_analyzer.py` (`analyze_curriculum_coverage_gaps`, `CoverageRules`):
- Uses configurable `CoverageRules` (`min_lessons_per_outcome`, `min_questions_per_outcome`, `max_lessons_before_duplicated`) without arbitrary percentages.
- Classifies each outcome into `FULLY_COVERED`, `PARTIALLY_COVERED`, `NOT_COVERED`, `MISALIGNED`, `DUPLICATED`, or `INSUFFICIENT_EVIDENCE` and checks `ConceptGraph` prerequisites.
