# VidyaSetu QA & AI Testing Report (Round 1 — Hybrid Offline-First)

**Date:** 2026-12-26  
**Owner:** Sai Harshini Eemani (AI Integration & Quality Assurance)  
**Test Suite:** `tests/test_prompts.py`, `tests/test_assistant.py`  
**Execution Command:** `python -m unittest discover -s tests -v`

---

## Summary of Round 1 Execution

- **Unit Tests Executed:** 20 (`test_prompts.py`: 6, `test_assistant.py`: 14)
- **Unit Test Result:** **20 Passed, 0 Failed** (`0.016s`) using mock Gemini clients (`_MockGeminiClient`).
- **Live Gemini API Verification:** **NOT EXECUTED** (`google-genai` is not installed and no live `GEMINI_API_KEY` was configured in Round 1).
- **Offline PWA / IndexedDB Integration Tests:** **NOT EXECUTED** (awaiting Round 2 frontend and backend integration).

---

## AI & Hybrid Cache Testing Cases

| Test ID | Description | Input | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- |
| `AI-01` | Telugu question handling (mocked online) | `question="కిరణజన్య సంయోగక్రియ అంటే ఏమిటి?"`, `language="te"`, `is_online=True` | `success=True`, `source="gemini_live"`, `is_generative=True`, Telugu text | Returned `source="gemini_live"`, `is_generative=True`, mocked Telugu text | **PASS (Mock)** |
| `AI-02` | English prompt templates & Class 8 guardrails | All 5 `PROMPT_TYPES`, `language="en"` | Valid prompts with Class 8 & no-invention rules | All 5 templates validated | **PASS** |
| `AI-03` | English practice question generation (mocked online) | `question="Cell Structure"`, `response_type="practice_questions"`, `is_online=True` | `success=True`, `source="gemini_live"`, `is_generative=True` | Returned `success=True`, `source="gemini_live"` | **PASS (Mock)** |
| `AI-04` | Empty question handling | `question="   "`, `language="en"` | `success=False`, `error.code="INVALID_INPUT"` | Returned `INVALID_INPUT`, `is_generative=False` | **PASS** |
| `AI-05` | Missing / placeholder API key | `AIConfig(api_key=None)` / `"your_api_key_here"` | `is_configured()=False`; uncached online query returns `API_KEY_MISSING` | Verified `API_KEY_MISSING` with `offline_fallback=True` | **PASS** |
| `AI-06` | Invalid API key error from SDK (mocked) | Mock client raises `401 Unauthorized` | `INVALID_API_KEY`, secret not leaked | Returned `INVALID_API_KEY`, key absent from output | **PASS (Mock)** |
| `AI-07` | API timeout error (mocked) | Mock client raises `TimeoutError` | `API_TIMEOUT`, `offline_fallback=True` | Returned `API_TIMEOUT`, `offline_fallback=True` | **PASS (Mock)** |
| `AI-08` | Network disconnection error (mocked) | Mock client raises `ConnectionError` | `NETWORK_ERROR`, `offline_fallback=True` | Returned `NETWORK_ERROR`, `offline_fallback=True` | **PASS (Mock)** |
| `AI-09` | Unexpected / empty API response (mocked) | Mock client returns `text="   "` | `UNEXPECTED_RESPONSE` | Returned `UNEXPECTED_RESPONSE` | **PASS (Mock)** |
| `AI-10` | Online response cached & reused offline | Online `"How does sound travel?"` then offline query | Offline skips Gemini (`call_count == 0`), returns `source="local_cache"`, `is_generative=False` | Verified `call_count == 0`, `source="local_cache"`, `is_generative=False` | **PASS (Mock)** |
| `AI-11` | Live Gemini API call with real credentials | Valid `GEMINI_API_KEY` + `google-genai` installed | Live Telugu & English responses from `gemini-2.5-flash` | Not executed (`google-genai` not installed; no live API key) | **NOT EXECUTED (Round 2)** |

---

## Offline Testing Cases

| Test ID | Description | Input / Precondition | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- | --- |
| `OFF-01` | Offline predefined explanation (zero Gemini calls) | `is_online=False`, `question="Explain photosynthesis"`, `language="te"` | Gemini `call_count == 0`; returns `source="predefined_offline"`, `is_generative=False` | Verified `call_count == 0`, `source="predefined_offline"`, `is_generative=False` | **PASS** |
| `OFF-02` | Offline downloaded lesson search | `is_online=False`, `question="What is malleability?"`, `downloaded_lessons=[...]` | Gemini `call_count == 0`; returns `source="downloaded_lesson"`, `is_generative=False` | Verified `call_count == 0`, `source="downloaded_lesson"`, matching section returned | **PASS** |
| `OFF-03` | Offline uncached dynamic AI feature notice | `is_online=False`, `response_type="practice_questions"`, uncached topic | Gemini `call_count == 0`; `error.code="OFFLINE_INTERNET_REQUIRED"`, `requires_internet=True` | Verified `OFFLINE_INTERNET_REQUIRED`, `requires_internet=True`, `is_generative=False` | **PASS** |
| `OFF-04` | Browser PWA offline lesson & quiz continuation | Internet disconnected in browser UI | Downloaded lessons & quizzes continue uninterrupted | Pending Round 2 frontend PWA + backend integration | **NOT EXECUTED (Round 2)** |
