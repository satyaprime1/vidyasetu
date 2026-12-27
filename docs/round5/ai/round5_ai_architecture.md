# VidyaSetu Round 5 AI Architecture (`docs/round5/ai/round5_ai_architecture.md`)

**Assigned Developer:** Satya (AI Developer)

## Core Components
- **Interactive Tutor (`ai/tutor/`):** `GuidedLearningEngine` + `InteractiveTeachingEngine` with automatic Telugu/English struggle detection (`_detect_student_struggle`) and `understanding_verified` gating before advancing stages.
- **Learner Intelligence (`ai/profiling/`):** Topic mastery (`mastered`, `developing`, `improving`, `needs_revision`, `insufficient_data`), `confidence` (`low`, `moderate`, `high`), performance trends, and `learning_consistency` (`consistent`, `variable`, `insufficient_data`).
- **Misconception Analysis (`ai/misconceptions/`):** Distinguishes `confirmed_pattern` (`>= 2` mistakes), `possible_careless_mistake` (single slip with `>= 80%` overall accuracy), and `isolated_slip`.
- **Adaptive Assessment & Personalisation (`ai/assessment/`, `ai/personalisation/`):** 4-distinct-option MCQ validation (`validate_mcq_list`), `question_id` & question deduplication, `assessment_mode` answer-hiding, prerequisite-aware learning paths, and offline revision notes.
- **6-Level Offline Retrieval (`ai/offline_engine.py`):** Exact cache → similar cache → local lesson content → predefined explanations → keyword/rule-based assistance → `OFFLINE_INTERNET_REQUIRED`.
