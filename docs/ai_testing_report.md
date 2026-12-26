# VidyaSetu AI & QA Testing Report (Round 2)

**Date:** 2026-12-27  
**Owner:** Sai Harshini Eemani (AI Development & Quality Assurance)  
**Test Runner:** `python -m unittest discover -s tests -v` *(note: `pytest` is not installed in this Python 3.13.9 environment; all test suites use `unittest.TestCase` and are `pytest`-compatible)*

---

## 1. Execution Summary

- **Total Automated Tests Executed:** 65 across 11 test files (`test_assistant.py`, `test_cache.py`, `test_context.py`, `test_gemini.py`, `test_integration.py`, `test_language.py`, `test_offline.py`, `test_offline_engine.py`, `test_prompts.py`, `test_quiz_generator.py`, `test_responses.py`)
- **Result:** **65 Passed, 0 Failed**
- **Live Gemini API Verification:** **NOT EXECUTED** (`google-genai` is not installed and `GEMINI_API_KEY` is not set)
- **Browser / Flask Live E2E:** **NOT EXECUTED** (awaiting Round 3 integration with Boga's Flask backend and Nihitha's React PWA)

---

## 2. Coverage Matrix

| Category | Scenarios Covered | Verification Method | Status |
| --- | --- | --- | --- |
| **Gemini Service** | Valid response, missing credentials, invalid API key, quota exceeded (`429`), timeout + transient retry, network failure, malformed/empty response | Mocked SDK client (`test_gemini.py`, `test_integration.py`) | **PASS (Mock)** |
| **Bilingual Language** | Telugu, English, explicit selection, `auto` detection, mismatch flag, mixed-script input | Unit tests (`test_language.py`, `test_assistant.py`) | **PASS** |
| **Offline Intelligence** | Zero Gemini calls offline, Level 1–5 hierarchy (`local_cache`, `local_content`, `predefined`, rule-based, `OFFLINE_INTERNET_REQUIRED`), persistent reload | Spy client + temp JSON cache (`test_offline_engine.py`, `test_offline.py`, `test_assistant.py`) | **PASS** |
| **Caching** | Normalized keys, context isolation (`lesson_id`/`subject`), TTL expiration, invalidation, corrupt JSON recovery | Temp file tests (`test_cache.py`, `test_integration.py`) | **PASS** |
| **Educational Outputs** | 4-option MCQ validation, `assessment_mode` answer hiding, local grading, revision notes & step-by-step validation, adaptive recommendations | Unit tests (`test_quiz_generator.py`, `test_prompts.py`) | **PASS** |
| **Context & Integration** | `lesson_based` vs `general`, invalid `class_level`, unrelated question warning, ambiguous query clarification, Flask JSON contract | Unit & contract tests (`test_context.py`, `test_integration.py`, `test_responses.py`) | **PASS** |
| **Live Gemini + E2E** | Real `GEMINI_API_KEY` call + live Flask + React IndexedDB | — | **NOT EXECUTED (Round 3)** |
