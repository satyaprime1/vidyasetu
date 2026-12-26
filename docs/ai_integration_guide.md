# VidyaSetu AI Integration Guide (For Backend & Frontend)

**Audience:** Boga Sai Charan (Flask Backend) & Nihitha (React PWA Frontend)  
**Author:** Sai Harshini Eemani (AI Integration & QA)

---

## 1. Backend Integration (`POST /api/assistant` — Boga Sai Charan)

Import and invoke `VidyaSetuAssistant` directly inside your Flask route without modifying `ai/`:

```python
from flask import jsonify, request
from ai import VidyaSetuAssistant

assistant = VidyaSetuAssistant()

@app.post("/api/assistant")
def ask_ai():
    data = request.get_json(silent=True) or {}
    result = assistant.ask(
        question=data.get("question", ""),
        language=data.get("language", "te"),
        response_type=data.get("response_type", "explanation"),
        lesson_context=data.get("lesson_context"),
        extra_context=data.get("extra_context"),
        is_online=data.get("is_online", True),
        downloaded_lessons=data.get("downloaded_lessons"),
    ).to_dict()

    if result["success"]:
        return jsonify(result), 200

    code = (result.get("error") or {}).get("code")
    status = 400 if code == "INVALID_INPUT" else 503
    return jsonify(result), status
```

### Request Parameters

| Field | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `question` | `string` | Yes | — | Non-empty student question or topic |
| `language` | `string` | No | `"te"` | `"te"` (Telugu), `"en"` (English), or `"bilingual"` |
| `response_type` | `string` | No | `"explanation"` | `"explanation"`, `"doubt_clarification"`, `"practice_questions"`, `"revision_notes"`, `"step_by_step"`, or `"quiz_feedback"` |
| `lesson_context` | `string` | No | `null` | Optional summary of the active lesson |
| `extra_context` | `string` | No | `null` | Optional quiz attempt or follow-up context |
| `is_online` | `boolean` | No | `true` | Pass `false` when offline so Gemini is never called |
| `downloaded_lessons` | `array` | No | `null` | Optional list of cached lesson dicts for offline search |

---

## 2. Expected JSON Responses

**Success (`200 OK`):**
```json
{
  "success": true,
  "source": "gemini",
  "language": "te",
  "response_type": "explanation",
  "response": "కిరణజన్య సంయోగక్రియ ద్వారా మొక్కలు ఆహారాన్ని తయారు చేస్తాయి...",
  "error": null,
  "is_generative": true,
  "requires_internet": false,
  "model": "gemini-2.5-flash"
}
```

**Offline Cache / Local Content (`200 OK`):**
```json
{
  "success": true,
  "source": "local_cache",
  "language": "en",
  "response_type": "doubt_clarification",
  "response": "Sound travels as longitudinal waves in air.",
  "error": null,
  "is_generative": false,
  "requires_internet": false,
  "model": "offline-cache"
}
```

**Error / Offline Internet Required (`400` or `503`):**
```json
{
  "success": false,
  "source": "none",
  "language": "en",
  "response_type": "practice_questions",
  "response": "",
  "error": {
    "code": "OFFLINE_INTERNET_REQUIRED",
    "message": "Internet connection is required for a new AI-generated response. Your downloaded lessons, cached explanations, and quizzes remain available offline.",
    "offline_fallback": true
  },
  "is_generative": false,
  "requires_internet": true,
  "model": "offline-local"
}
```

---

## 3. Frontend Integration Guidelines (Nihitha)

1. **Online vs. Offline Handling:**
   - When `navigator.onLine` is `false`, check IndexedDB cached explanations and downloaded lessons **locally first**; if calling a local/backend helper, pass `is_online: false`.
   - When `requires_internet === true` or network fails, display a clear banner: *"Internet connection is required for a new AI-generated response. Downloaded lessons and quizzes remain available offline."*
2. **Honest Source Badges:**
   - `source === "gemini"` (`is_generative === true`) → Badge: **Gemini AI**
   - `source === "local_cache"` → Badge: **Saved Offline**
   - `source === "local_content"` → Badge: **Offline Lesson Summary**
   - Never label `local_cache` or `local_content` as Gemini AI.
3. **Never Store Secrets in `src/`:** `GEMINI_API_KEY` belongs strictly in the backend `.env` file.

---

## 4. API Key & Environment Configuration

In the backend `.env` file (gitignored, never committed):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TIMEOUT_SECONDS=15
```
