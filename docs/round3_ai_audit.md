# VidyaSetu Round 3 AI System Audit (`round3_ai_audit.md`)

**Auditor:** Sai Harshini Eemani (AI Development & Quality Assurance)  
**Date:** 2026-12-27

---

## 1. Existing Working Features (Verified)

- **Gemini Integration (`ai/gemini_service.py`, `ai/config.py`):** Loads `GEMINI_API_KEY`, `GEMINI_MODEL`, and `GEMINI_TIMEOUT_SECONDS` from env; classifies `API_TIMEOUT`, `QUOTA_EXCEEDED`, `NETWORK_ERROR`, `INVALID_API_KEY`, and `UNEXPECTED_RESPONSE`; retries only transient failures.
- **Context-Aware Tutor (`ai/context_manager.py`, `ai/prompt_engine.py`, `ai/assistant.py`):** Supports `class_level`, `subject`, `chapter`, `lesson_id`, `lesson_content`, bounded `conversation_history`, `learning_progress`, ambiguity detection, relevance checks, and 8 tutoring modes.
- **Offline Intelligence (`ai/offline_engine.py`, `ai/offline_assistant.py`, `ai/cache_manager.py`):** 5-level offline retrieval (exact cache → relevant cache → downloaded lessons → predefined/rule-based → `OFFLINE_INTERNET_REQUIRED`), TTL expiration, `invalidate_on_lesson_change()`, and hit/miss stats.
- **Bilingual Support (`ai/language_handler.py`):** Telugu, English, bilingual, and `auto` detection, mismatch flagging, and `check_output_language_consistency()`.
- **Adaptive Engine & Evaluator (`ai/adaptive_engine.py`, `ai/evaluator.py`):** Explainable performance analysis and response quality evaluation with `needs_human_review=True` and `factual_truth_guaranteed=False`.
- **AI Automated Tests:** All 77 AI-scoped unit/integration/E2E tests pass with mocked Gemini clients. *(Note: `backend/` is currently absent from the working tree on disk, causing `test_backend_api.py` and `test_backend_sync_db.py` to fail import; left untouched as backend-owned.)*

---

## 2. Missing Functionality & Improvements Identified

1. **Mandatory `question_id` & Duplicate Question Prevention (`ai/response_validator.py`, `ai/quiz_generator.py`):**
   - `validate_mcq_list()` did not enforce/assign a unique `question_id` per question or reject duplicate question text within the same quiz.
   - `VALID_QUIZ_TYPES` lacked `"numerical"` for numerical problem quizzes.
2. **Adaptive Recommendation Phrasing (`ai/adaptive_engine.py`):**
   - Align personalized suggestions to explicitly recommend challenging questions for improved topics and simpler explanations/revision for repeated mistakes.
3. **Bilingual Test Dataset (`tests/test_bilingual_dataset.py`):**
   - Dedicated bilingual test dataset covering Science, Mathematics, and mixed Telugu-English queries with scientific symbols (`H2O`, `CO2`, `P = F / A`).
4. **Documentation (`docs/ai_personalisation.md`):**
   - Needed dedicated documentation of adaptive learning, context-aware tutoring, and quiz personalisation.

---

## 3. Files to Modify / Create (AI & QA Scope Only)

- Modify: `ai/response_validator.py`, `ai/quiz_generator.py`, `ai/adaptive_engine.py`, `docs/ai_testing_report.md`
- Create: `docs/round3_ai_audit.md`, `docs/ai_personalisation.md`, `tests/test_bilingual_dataset.py`

## 4. Integration Dependencies & Testing Requirements

- **Backend (Boga Sai Charan):** `POST /api/assistant` and quiz persistence/scoring via `ai.VidyaSetuAssistant`, `ai.validate_mcq_list`, and `ai.analyze_student_performance`.
- **Frontend (Nihitha):** Passes `language`, `lesson_id`, `lesson_content`, `is_online`, and `downloaded_lessons`; stores cached explanations in existing IndexedDB.
- **Testing:** Run AI QA tests with mocked Gemini clients; keep live Gemini API tests optional and separate.
