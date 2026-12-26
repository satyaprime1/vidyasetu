# VidyaSetu Hybrid Offline-First AI Architecture (`ai/`)

**Event:** HyperLearningTech Winter Hackathon 2026  
**Team:** HEXO ELITE  
**Module Owner:** Sai Harshini Eemani (AI Integration & Quality Assurance)

---

## 1. Offline-First Hybrid Principle

VidyaSetu is an **offline-first** application. **Google Gemini API is never required for the core learning experience** (reading lessons, completing quizzes, saving notes, or viewing local explanations).

| Mode | Behavior | `source` | `is_generative` |
| --- | --- | --- | --- |
| **Online Mode (`is_online=True`)** | Calls Gemini API for dynamic Telugu/English explanations, practice questions, and revision notes; caches useful responses locally | `"gemini_live"` | `true` |
| **Offline Mode (`is_online=False`)** | **Never calls Gemini API.** Checks local cache -> predefined Class 8 explanations -> downloaded lesson search | `"local_cache"`, `"predefined_offline"`, `"downloaded_lesson"` | `false` |
| **Offline Uncached Dynamic Request** | Returns `OFFLINE_INTERNET_REQUIRED` with `requires_internet=true` so UI informs the student clearly | `"none"` | `false` |

> **Honest Attribution:** Offline fallback responses are **never** labeled or described as generative AI (`is_generative: false`).

---

## 2. Hybrid Architecture Diagram

```mermaid
flowchart TB
    Req["Student Request (question, language, response_type, is_online)"]
    Req --> CheckOnline{"is_online == True?"}

    CheckOnline -- "Yes (Online Mode)" --> Gemini["Google Gemini API (gemini-2.5-flash)"]
    Gemini -- "Success" --> SaveCache["Save to AIResponseCache (ai/cache.py)"]
    SaveCache --> LiveOut["Return source='gemini_live', is_generative=true"]
    Gemini -- "Timeout / Network / Key Error" --> OfflinePipe

    CheckOnline -- "No (Offline Mode - Zero API Calls)" --> OfflinePipe["Offline Assistance Pipeline"]
    OfflinePipe --> CacheHit{"1. Local Cache Hit?"}
    CacheHit -- "Yes" --> CacheOut["Return source='local_cache', is_generative=false"]
    CacheHit -- "No" --> PredefHit{"2. Predefined Class 8 Match?"}
    PredefHit -- "Yes" --> PredefOut["Return source='predefined_offline', is_generative=false"]
    PredefHit -- "No" --> LessonHit{"3. Downloaded Lesson Match?"}
    LessonHit -- "Yes" --> LessonOut["Return source='downloaded_lesson', is_generative=false"]
    LessonHit -- "No" --> NetReq["Return OFFLINE_INTERNET_REQUIRED (requires_internet=true)"]
```

---

## 3. Prompt Engineering & Telugu/English Support (`ai/prompts.py`)

- Supports `te` (Telugu), `en` (English), and `bilingual` modes.
- Five reusable Class 8 templates: `concept_explanation`, `doubt_clarification`, `practice_questions`, `revision_notes`, and `quiz_feedback`.
- Enforces simple middle-school language, everyday examples, and explicit rules against inventing textbook facts.

---

## 4. Standardized JSON Response Format (`AIResponse.to_dict()`)

**Live Gemini Response (`is_generative: true`):**
```json
{
  "success": true,
  "response_text": "కిరణజన్య సంయోగక్రియ ద్వారా మొక్కలు ఆహారాన్ని తయారు చేస్తాయి...",
  "language": "te",
  "response_type": "concept_explanation",
  "model": "gemini-2.5-flash",
  "source": "gemini_live",
  "is_generative": true,
  "requires_internet": false,
  "error": null
}
```

**Offline Cached / Local Explanation (`is_generative: false`):**
```json
{
  "success": true,
  "response_text": "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] ...",
  "language": "te",
  "response_type": "concept_explanation",
  "model": "offline-local",
  "source": "predefined_offline",
  "is_generative": false,
  "requires_internet": false,
  "error": null
}
```

**Offline Request Requiring Internet (`requires_internet: true`):**
```json
{
  "success": false,
  "response_text": "",
  "language": "en",
  "response_type": "practice_questions",
  "model": "offline-local",
  "source": "none",
  "is_generative": false,
  "requires_internet": true,
  "error": {
    "code": "OFFLINE_INTERNET_REQUIRED",
    "message": "This AI feature requires an internet connection. Your downloaded lessons, notes, and quizzes remain available offline.",
    "offline_fallback": true
  }
}
```

---

## 5. API Key Security & Resilience

- `GEMINI_API_KEY` is loaded strictly from server-side environment variables via `python-dotenv`.
- Placeholder keys are rejected by `AIConfig.is_configured()`, and `AIConfig.safe_summary()` never exposes secrets.
- Corrupt or unreadable cache files are safely ignored so core learning never crashes.
