# Round 7 AI Demonstration

## Case 1 — Successful Grounded Evaluation
1. Question: `"Calculate pressure for 20 N force on 4 m^2 area."`
2. Student Answer: `"Pressure = Force / Area = 5 Pa"` (`expected_numeric=5.0`, `required_steps=["Force / Area", "5 Pa"]`, `max_marks=2.0`).
3. Result: `marks_awarded=2.0`, `numeric_matched=True`, `missing_steps=[]`, `consistency_check.consistent=True`, `human_review.needs_human_review=False`.
4. `TrustValidationPipeline.validate()` with `PHY_ELEC` lesson source: `decision="approved"`, `approved=True`, `source_classification="lesson_grounded"`.

## Case 2 — Uncertain OCR / Fabricated Reference Escalation
1. Low-confidence OCR (`ocr_confidence=0.45`): `evaluate_subjective_answer()` sets `human_review.needs_human_review=True` with `identified_issue="low_ocr_confidence"` and structured `review_record`.
2. Fabricated Citation (`lesson_id="FAKE_LESSON"`): `TrustValidationPipeline.validate()` returns `approved=False`, `decision="safe_fallback_fabricated_citation"`.
