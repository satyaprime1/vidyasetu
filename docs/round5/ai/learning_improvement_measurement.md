# Learning Improvement Measurement (`ai/learning_intelligence/learning_evaluator.py`)

Compares comparable pre-assessment and post-assessment scores:
- `classify_mastery_stage(accuracy_percent, attempts)` assigns `Not Started` (`0` attempts), `Emerging` (`< 2` attempts), `Mastered` (`>= 85%`), `Developing` (`60–84%`), or `Needs Reassessment` (`< 60%`).
- `measure_learning_improvement(...)` reports `pre_assessment`, `post_assessment`, `observed_delta_percent`, `corrected_misconceptions`, and a factual `observation` without claiming sole AI causality.
