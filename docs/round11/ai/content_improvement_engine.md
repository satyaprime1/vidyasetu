# Content Improvement Engine

Implemented in `ai/curriculum_intelligence/improvement_recommender.py` (`generate_content_improvements`):
- Converts coverage gaps, memorisation-only alerts, multimodal inconsistencies, and multilingual misalignments into structured recommendations.
- Every recommendation includes `identified_problem`, `source_evidence`, `affected_learning_outcome`, `suggested_improvement`, `educational_justification`, `confidence`, `human_review_required=True`, and `auto_published=False`.
