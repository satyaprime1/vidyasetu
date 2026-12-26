# Round 4 AI Integration Guide (Backend & Frontend)

**Developer:** Satya (AI Development & QA)

## 1. Backend Integration (Boga Sai Charan)
All Round 4 capabilities are exported directly from `ai`:
- **Tutor & Guided Teaching:** `VidyaSetuAssistant().ask(...)`, `GuidedLearningEngine().guide(...)`, `InteractiveTeachingEngine().step(session, ...)`
- **Profiling & Learning Paths:** `build_learner_profile(progress_records, quiz_attempts)`, `generate_learning_path(...)`
- **Misconceptions & Assessment:** `detect_misconceptions(...)`, `generate_corrective_explanation(...)`, `plan_assessment(...)`, `select_questions_for_learner(...)`, `analyze_submission_feedback(...)`
- **Session Summary:** `analyze_learning_session(session_data)`

## 2. Frontend Integration (Nihitha)
- Pass `lesson_id`, `lesson_content`, `language` (`te` | `en` | `bilingual` | `auto`), `is_online`, and IndexedDB `downloaded_lessons`.
- Display `source` badges honestly (`gemini` vs `local_cache` / `local_content` / `predefined`).
- Render `verification_question` in guided sessions and hide `correct_answer`/`explanation` when `assessment_mode=True`.
