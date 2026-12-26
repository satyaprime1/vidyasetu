# VidyaSetu Hybrid Offline-First AI Architecture (`ai/`)

**Event:** HyperLearningTech Winter Hackathon 2026  
**Team:** HEXO ELITE  
**Module Owner:** Sai Harshini Eemani (AI Integration & Quality Assurance)

---

## 1. Offline-First Hybrid Principle

VidyaSetu is an **offline-first** application. **Google Gemini API is never required for the core learning experience** (reading lessons, completing quizzes, saving notes, or viewing local explanations).

| Mode | Behavior | `source` | `is_generative` |
| --- | --- | --- | --- |
| **Online Mode (`is_online=True`)** | Calls Gemini API for dynamic Telugu/English explanations, practice questions, revision notes, and step-by-step solutions; caches useful responses locally | `"gemini"` | `true` |
| **Offline Mode (`is_online=False`)** | **Never calls Gemini API.** Searches local cache (`AIResponseCache`) -> downloaded lesson content -> predefined Class 8 explanations | `"local_cache"` or `"local_content"` | `false` |
| **Offline Uncached Request** | Returns `OFFLINE_INTERNET_REQUIRED` with `requires_internet=true` | `"none"` | `false` |

---

## 2. Hybrid Architecture Diagram

```mermaid
flowchart TB
    Req["Student Request (question, language, response_type, is_online)"]
    Req --> CheckOnline{"is_online == True?"}

    CheckOnline -- "Yes (Online Mode)" --> Gemini["Google Gemini API (gemini-2.5-flash)"]
    Gemini -- "Success" --> SaveCache["Save to AIResponseCache (ai/cache.py)"]
    SaveCache --> LiveOut["Return source='gemini', is_generative=true"]
    Gemini -- "Timeout / Network / Key Error" --> OfflinePipe

    CheckOnline -- "No (Offline Mode - Zero API Calls)" --> OfflinePipe["Offline Assistance Pipeline"]
    OfflinePipe --> CacheHit{"1. Local Cache Hit?"}
    CacheHit -- "Yes" --> CacheOut["Return source='local_cache', is_generative=false"]
    CacheHit -- "No" --> ContentHit{"2. Downloaded Lesson or Predefined Match?"}
    ContentHit -- "Yes" --> ContentOut["Return source='local_content', is_generative=false"]
    ContentHit -- "No" --> NetReq["Return OFFLINE_INTERNET_REQUIRED (requires_internet=true)"]
```

---

## 3. Prompt Engineering & Telugu/English Support (`ai/prompts.py`)

- Supports `te` (Telugu), `en` (English), and `bilingual` modes.
- Six reusable Class 8 templates: `explanation` (alias `concept_explanation`), `doubt_clarification`, `practice_questions`, `revision_notes`, `step_by_step`, and `quiz_feedback`.
- Enforces simple middle-school language, everyday examples, and explicit rules against inventing textbook facts.

---

## 4. API Key Security & Resilience

- `.env` and `ai/.cache/` are excluded in `.gitignore`.
- `GEMINI_API_KEY` is loaded strictly from environment variables via `python-dotenv`.
- Placeholder keys are rejected by `AIConfig.is_configured()`, and `AIConfig.safe_summary()` never exposes secrets.
- For full backend/frontend integration details, see [ai_integration_guide.md](ai_integration_guide.md).
