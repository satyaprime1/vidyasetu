# Round 5 AI Integration Contracts (`round5_integration_contracts.md`)

## Backend (Boga Sai Charan)
- **Assistant (`POST /api/assistant`):** Calls `ai.VidyaSetuAssistant().ask(...)` and returns `{ success, source, language, response_type, response, error, is_generative, requires_internet, model, context_mode, latency_ms, structured_data }`.
- **Tutor Sessions:** `InteractiveTeachingEngine().step(session, ...)` returns `teaching_stage`, `next_stage`, `understanding_verified`, and `recommended_next_activity`.
- **Profiling & Paths:** `build_learner_profile(progress_records, quiz_attempts)` returns `topic_profiles`, `learning_consistency`; `generate_learning_path(...)` returns `ready_for_harder_concept` & `readiness_reason`.
- **Misconceptions:** `verify_misconception_corrected(...)` evaluates follow-up responses (`corrected`, `persisting`, `insufficient_evidence`).

## Frontend (Nihitha)
- Send `language`, `lesson_id`, `lesson_content`, `is_online`, and IndexedDB `downloaded_lessons`.
- Display `source` honestly (`gemini` vs `local_cache` / `local_content` / `predefined`).
- Hide `correct_answer` and `explanation` when `assessment_mode=true`.
