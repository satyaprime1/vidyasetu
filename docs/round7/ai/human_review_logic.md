# Human-in-the-Loop Review Logic

**Module:** `ai/trust_engine/review_recommender.py` (`evaluate_review_need`)

Triggers `needs_human_review=True` and emits a structured `review_record` (`original_question`, `student_answer`, `proposed_evaluation`, `awarded_marks`, `confidence`, `uncertainty`, `identified_issue`, `reason_for_review`) when:
- `input_mode == "image"` without extracted text (`unclear_image_or_ocr_required`)
- `ocr_confidence < 0.70` (`low_ocr_confidence`)
- `rubric_ambiguous` (`ambiguous_rubric`)
- `multiple_valid_answers` (`multiple_valid_answers`)
- `sources_conflicting` (`conflicting_sources`)
- `stages_disagree` (`evaluation_stage_disagreement`)
- `insufficient_evidence` (`insufficient_evidence`)
- `confidence < 0.55` (`low_confidence`)
