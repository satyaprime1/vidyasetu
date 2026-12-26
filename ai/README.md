# VidyaSetu Hybrid AI Engine (`ai/`)

Context-aware, bilingual (Telugu & English), offline-first AI learning assistant for Class 8 students.

## Architecture Overview

- `config.py` — Environment configuration (`GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `AI_CACHE_PATH`).
- `language_handler.py` — Explicit selection (`te`, `en`, `bilingual`, `auto`), Telugu/English script detection, mixed-language and mismatch detection.
- `context_manager.py` — `LearningContext` (`class_level`, `subject`, `chapter`, `lesson_id`, `lesson_content`), ambiguity detection, and lightweight lesson-relevance checks.
- `prompt_engine.py` (and `prompts.py` alias) — Class 8 educational tutor prompts for explanations, doubt clarification, step-by-step solving, practice questions, revision notes, quiz feedback, and chapter summaries.
- `gemini_service.py` — Google GenAI SDK wrapper with timeout management, quota (`QUOTA_EXCEEDED`) handling, and selective transient retry (`API_TIMEOUT`, `NETWORK_ERROR`).
- `cache_manager.py` (and `cache.py` alias) — Context-aware, TTL-enabled persistent JSON cache with invalidation by `lesson_id` / `subject`.
- `offline_engine.py` & `offline_assistant.py` — 5-level offline assistance hierarchy (cache → downloaded lessons → predefined Telugu/English → rule-based guides → clear internet-required notice).
- `quiz_generator.py` — Structured MCQ parser, `assessment_mode` answer-hiding, local grading, and rule-based revision recommendations.
- `response_validator.py` & `response_handler.py` — Strict JSON/MCQ/notes/step validation and standardized `AIResponse` serialization.
- `assistant.py` — `VidyaSetuAssistant` orchestrator.

## Dependencies

```bash
pip install google-genai python-dotenv
```

*(Unit & integration tests run with `python -m unittest discover -s tests -v` using mocked Gemini clients when live credentials are unavailable.)*
