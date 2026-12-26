# VidyaSetu Hybrid Offline-First AI Architecture (`ai/`)

**Event:** HyperLearningTech Winter Hackathon 2026  
**Team:** HEXO ELITE  
**Module Owner:** Sai Harshini Eemani (AI Integration & Quality Assurance)

---

## 1. Offline-First Hybrid Principle

VidyaSetu is an **offline-first** application. **Google Gemini API is never required for the core learning experience** (reading lessons, completing quizzes, saving notes, or viewing local explanations).

| Mode | Behavior | `source` | `is_generative` |
| --- | --- | --- | --- |
| **Online Mode (`is_online=True`)** | Calls Gemini API via `GeminiService` for dynamic Telugu/English explanations, practice questions, revision notes, and step-by-step solutions; caches useful responses locally | `"gemini"` | `true` |
| **Offline Mode (`is_online=False`)** | **Never calls Gemini API.** Searches local cache (`AIResponseCache`) -> downloaded lesson content -> predefined Class 8 explanations -> rule-based study guides | `"local_cache"` or `"local_content"` | `false` |
| **Offline Uncached Request** | Returns `OFFLINE_INTERNET_REQUIRED` with `requires_internet=true` | `"none"` | `false` |

---

## 2. Module Breakdown (`ai/`)

- `config.py` — Environment config (`GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, `AI_CACHE_PATH`).
- `prompts.py` — Class 8 system instructions and 6 educational templates (`explanation`, `doubt_clarification`, `practice_questions`, `revision_notes`, `step_by_step`, `quiz_feedback`).
- `gemini_service.py` — Google GenAI SDK wrapper with timeout, quota (`QUOTA_EXCEEDED`), network, key, and empty-response handling.
- `response_handler.py` — Standardized `AIResponse` JSON contract and exception classifier.
- `cache.py` — Persistent JSON cache (`AIResponseCache`).
- `offline_assistant.py` — Downloaded lesson search, predefined Telugu/English explanations, and rule-based offline guides.
- `assistant.py` — `VidyaSetuAssistant` hybrid orchestrator.

---

## 3. Hybrid Architecture Diagram

```mermaid
flowchart TB
    Req["Student Request (question, language, response_type, is_online)"]
    Req --> CheckOnline{"is_online == True?"}

    CheckOnline -- "Yes (Online Mode)" --> Gemini["GeminiService (ai/gemini_service.py)"]
    Gemini -- "Success" --> SaveCache["Save to AIResponseCache (ai/cache.py)"]
    SaveCache --> LiveOut["Return source='gemini', is_generative=true"]
    Gemini -- "Timeout / Quota / Network / Key Error" --> OfflinePipe

    CheckOnline -- "No (Offline Mode - Zero API Calls)" --> OfflinePipe["Offline Assistance Pipeline"]
    OfflinePipe --> CacheHit{"1. Local Cache Hit?"}
    CacheHit -- "Yes" --> CacheOut["Return source='local_cache', is_generative=false"]
    CacheHit -- "No" --> ContentHit{"2. Lesson / Predefined / Rule-Based Match?"}
    ContentHit -- "Yes" --> ContentOut["Return source='local_content', is_generative=false"]
    ContentHit -- "No" --> NetReq["Return OFFLINE_INTERNET_REQUIRED (requires_internet=true)"]
```

---

## 4. API Key Security & Integration

- `.env` and `ai/.cache/` are excluded in `.gitignore`.
- `GEMINI_API_KEY` is loaded strictly from environment variables via `python-dotenv`.
- Placeholder keys are rejected by `AIConfig.is_configured()`, and `AIConfig.safe_summary()` never exposes secrets.
- For backend/frontend integration details, see [ai_integration_guide.md](ai_integration_guide.md).
