# VidyaSetu Hybrid Offline-First AI Module (`ai/`)

Offline-first Google Gemini + local learning assistance module for Class 8 Telugu and English students.

## Core Guarantee

**Gemini API is never required for core learning.**
- **Online Mode (`is_online=True`):** Calls Google Gemini API for dynamic explanations, practice questions, and revision notes, and caches useful responses locally.
- **Offline Mode (`is_online=False`):** Never attempts Gemini API calls; resolves from local cache, predefined Class 8 summaries, or downloaded lesson content, and clearly distinguishes local assistance (`is_generative=False`) from live Gemini responses (`is_generative=True`).

## Files

- `config.py` — Loads `GEMINI_API_KEY` and model options from environment variables.
- `prompts.py` — Reusable Class 8 educational prompt templates (`concept_explanation`, `doubt_clarification`, `practice_questions`, `revision_notes`, `quiz_feedback`).
- `cache.py` — Local JSON cache (`AIResponseCache`) for offline access to previously fetched explanations.
- `offline_assistant.py` — Predefined Class 8 Telugu/English explanations and downloaded lesson search.
- `assistant.py` — `VidyaSetuAssistant` hybrid orchestrator returning a standardized `AIResponse`.

## Required Dependencies

For live Google Gemini API calls (Round 2):

```bash
pip install google-genai python-dotenv
```

*(Note: `python-dotenv` is installed; `google-genai` is required when enabling live Gemini requests. Unit tests use mock clients and run without live credentials.)*

## Flask Integration Example (For Boga Sai Charan)

```python
from ai import VidyaSetuAssistant

assistant = VidyaSetuAssistant()

result = assistant.ask(
    question=data.get("question", ""),
    language=data.get("language", "te"),
    response_type=data.get("response_type", "concept_explanation"),
    lesson_context=lesson_summary,
    is_online=data.get("is_online", True),
    downloaded_lessons=cached_lessons,
).to_dict()

status_code = 200 if result["success"] else (400 if result["error"]["code"] == "INVALID_INPUT" else 503)
return jsonify(result), status_code
```
