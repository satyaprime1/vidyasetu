# VidyaSetu AI Personalisation & Adaptive Learning (`ai_personalisation.md`)

**Owner:** Sai Harshini Eemani (AI Development & Quality Assurance)

---

## 1. Context-Aware Tutoring (`ai/context_manager.py`, `ai/prompt_engine.py`)

`LearningContext` enriches prompts with:
- `class_level`, `subject`, `chapter`, `lesson_id`, `lesson_content`
- `preferred_language` (`te`, `en`, `bilingual`, `auto`)
- Bounded `conversation_history` (last 4 turns via `trim_conversation_history`)
- `learning_progress` summary

Answers prioritize `lesson_content`, detect ambiguous queries (`CLARIFICATION_NEEDED`), and warn when a question falls outside supplied lesson text.

---

## 2. Adaptive Learning Engine (`ai/adaptive_engine.py`)

`analyze_student_performance(progress_records, quiz_attempts)` uses **actual backend activity only** (never inventing marks or claiming psychological diagnosis) to compute:
- `repeatedly_incorrect_topics` (topics missed 2+ times)
- `weak_quiz_areas` (lessons with average score `< 60%`)
- `uncompleted_lessons` (progress status != `"completed"`)
- `recently_improved_topics` (score improved by `>= 15` percentage points)
- `recommended_difficulty` (`easy`, `medium`, `hard`)
- Explainable `suggestions` (e.g., simpler explanations for repeated mistakes, challenging questions for improved topics).

---

## 3. Adaptive Quiz Generation (`ai/quiz_generator.py`, `ai/response_validator.py`)

- Supports `concept_based`, `application_based`, `numerical`, `revision_quiz`, and `topic_assessment` across `easy`, `medium`, and `challenging`/`hard` difficulty.
- Every question includes a unique `question_id`, `question`, 4 `options`, `correct_answer`, `explanation`, `difficulty`, and `topic`.
- Duplicate questions and duplicate `question_id`s are rejected; `assessment_mode=True` strips `correct_answer` and `explanation` before student submission.
