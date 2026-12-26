# VidyaSetu Adaptive Learning & Quiz Engine (`ai/adaptive_engine.py`, `ai/quiz_generator.py`)

**Owner:** Sai Harshini Eemani (AI Development & Quality Assurance)

---

## 1. Explainable Performance Analysis (`analyze_student_performance`)

Uses **only actual backend `progress_records` and `quiz_attempts`** (never fabricates marks or diagnoses abilities) to identify:
- `repeatedly_incorrect_topics` (missed `>= 2` times)
- `weak_quiz_areas` (average score `< 60%`)
- `uncompleted_lessons` (status != `"completed"`)
- `recently_improved_topics` (score improved by `>= 15` percentage points)
- `recommended_difficulty` (`easy` `< 55%`, `medium` `55–79%`, `hard` `>= 80%`)

Each structured item in `recommendations` contains:
`topic`, `recommendation`, `reason`, `suggested_difficulty`, `related_lesson`.

---

## 2. Adaptive Quiz Generation & Validation

- Supports `concept_based`, `application_based`, `numerical`, `revision_quiz`, and `topic_assessment` across `easy`, `medium`, and `hard`/`challenging`.
- `validate_mcq_list()` enforces unique `question_id`, unique normalized `question` text, 4 non-empty options, valid `correct_answer`, non-empty `explanation`, `difficulty`, and `topic`.
- On invalid Gemini quiz output, `VidyaSetuAssistant` performs one controlled regeneration attempt before falling back safely.
- `assessment_mode=True` strips `correct_answer` and `explanation` prior to submission.
