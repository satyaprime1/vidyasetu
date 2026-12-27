# Answer Evaluation Reliability

Extended `ai/assessment_intelligence/subjective_answer_evaluator.py` (`evaluate_subjective_answer`) without duplicating it:
- Alternative correct answer recognition (`alternative_answers`).
- Numeric/mathematical equivalence checking (`expected_numeric`, `numeric_tolerance`).
- Missing-step detection (`required_steps`).
- Mark-vs-explanation consistency verification (`check_marking_consistency`).
- Human-review escalation (`evaluate_review_need`) for low OCR confidence, ambiguous rubrics, or stage disagreement.
- Explicit disclaimer: automated practice marking is not equivalent to official teacher evaluation.
