# VidyaSetu Hybrid Offline-First AI Module (`ai/`)

Offline-first Google Gemini + local learning assistance module for Class 8 Telugu and English students.

## Core Guarantee

**Gemini API is never required for core learning.**
- **Online Mode (`is_online=True`):** Calls Google Gemini API (`source="gemini"`, `is_generative=True`) and caches suitable responses locally.
- **Offline Mode (`is_online=False`):** Never attempts Gemini API calls; resolves from local cache (`source="local_cache"`), downloaded lessons or predefined summaries (`source="local_content"`), or returns `OFFLINE_INTERNET_REQUIRED` (`requires_internet=True`).

## Files

- `config.py` — Loads `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, and `AI_CACHE_PATH` from environment variables.
- `prompts.py` — Reusable Class 8 educational prompt templates (`explanation`, `doubt_clarification`, `practice_questions`, `revision_notes`, `step_by_step`, `quiz_feedback`).
- `cache.py` — Local JSON cache (`AIResponseCache`) for offline access to previously fetched explanations.
- `offline_assistant.py` — Predefined Class 8 Telugu/English explanations and downloaded lesson search.
- `assistant.py` — `VidyaSetuAssistant` hybrid orchestrator returning a standardized `AIResponse`.

## Required Dependencies

For live Google Gemini API calls:

```bash
pip install google-genai python-dotenv
```

*(Note: `python-dotenv` is installed; `google-genai` is required when enabling live Gemini requests. Unit tests use mock clients and run without live credentials.)*
