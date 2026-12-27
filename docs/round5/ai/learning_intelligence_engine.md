# AI Learning Intelligence Engine (`ai/learning_intelligence/`)

**Flow:** `ASSESS -> ANALYSE -> IDENTIFY -> TEACH -> PRACTISE -> REASSESS -> IMPROVE`

- `diagnostic_assessment.py` — Generates lesson-grounded diagnostic checks avoiding repeated `question_id`s.
- `engine.py` (`LearningIntelligenceEngine`) — Orchestrates diagnostic assessment, `build_learner_profile`, `detect_misconceptions`, `GuidedLearningEngine` + `generate_corrective_explanation`, targeted practice selection, `verify_misconception_corrected`, `measure_learning_improvement`, and `generate_learning_path`.
- `learning_evaluator.py` — Transparent mastery classification (`Not Started`, `Emerging`, `Developing`, `Mastered`, `Needs Reassessment`) and factual pre/post score delta reporting.
