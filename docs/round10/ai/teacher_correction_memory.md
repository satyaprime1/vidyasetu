# Teacher Correction Memory

Implemented in `ai/feedback_intelligence/correction_memory.py` (`CorrectionMemoryStore`):
- Captures `original_output`, `lesson_ref`, `concept_ref`, `identified_error`, `corrected_explanation`, `reviewer_ref`, `review_status`, `prompt_version`, `model_version`, and `timestamp`.
- Enforces duplicate detection, version increments, audit history, and strict retrieval of `review_status == "approved"` corrections only.
- Exposes `export_contract()` for backend persistence without implementing DB schemas.
