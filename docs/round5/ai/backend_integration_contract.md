# Backend Integration Contract (For Boga Sai Charan)

**Endpoint:** `POST /api/assistant` (delegates to `ai.VidyaSetuAssistant.ask(...)`)

- **Request:** `{ question, language, subject, class_level, lesson_id, lesson_content, mode, is_online, downloaded_lessons, conversation_history, learning_progress, assessment_mode }`
- **Response:** `{ success, source, language, response_type, response, error, is_generative, requires_internet, model, context_mode, latency_ms, structured_data }`
- **Profiling & Paths:** Pass real `progress_records` and `quiz_attempts` from SQLite into `ai.build_learner_profile(...)` and `ai.generate_learning_path(...)`.
- **Quiz Evaluation:** AI generates & validates 4-distinct-option MCQs (`question_id` included); Backend evaluates answers and persists scores.
