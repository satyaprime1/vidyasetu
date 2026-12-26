# VidyaSetu QA & AI Testing Report (Round 2)

**Date:** 2026-12-27  
**Owner:** Sai Harshini Eemani (AI Integration & Quality Assurance)  
**Test Suites:** `test_assistant.py` (14), `test_prompts.py` (8), `test_gemini.py` (6), `test_offline.py` (3), `test_cache.py` (3), `test_responses.py` (3)  
**Execution Command:** `python -m unittest discover -s tests -v`

---

## Summary of Round 2 Execution

- **Unit Tests Executed:** 37 across 6 test modules
- **Unit Test Result:** **37 Passed, 0 Failed** (`0.048s`) using mock Gemini clients for SDK paths
- **Live Gemini API Verification:** **NOT EXECUTED** (`google-genai` is not installed and `GEMINI_API_KEY` is not set in the environment)
- **Browser / Flask End-to-End Integration:** **NOT EXECUTED** (awaiting Round 3 integration with Boga's Flask backend and Nihitha's React PWA)

---

## Round 2 Required QA Scenarios

| Scenario # | Description | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- |
| 1 | Valid English question | `success=True`, `source="gemini"`, `language="en"`, `is_generative=True` | Verified via `test_01_valid_english_question` & `test_gemini.py` | **PASS (Mock)** |
| 2 | Valid Telugu question | `success=True`, `source="gemini"`, `language="te"`, Telugu `response` | Verified via `test_02_valid_telugu_question` | **PASS (Mock)** |
| 3 | Empty question | `success=False`, `source="none"`, `error.code="INVALID_INPUT"` | Verified via `test_03_empty_question` | **PASS** |
| 4 | Missing API key | `success=False`, `error.code="API_KEY_MISSING"`, `offline_fallback=True` | Verified via `test_04_missing_api_key` & `test_gemini.py` | **PASS** |
| 5 | Gemini API timeout | `success=False`, `error.code="API_TIMEOUT"`, `offline_fallback=True` | Verified via `test_05_gemini_api_timeout` & `test_gemini.py` | **PASS (Mock)** |
| 6 | Invalid / empty API response | `success=False`, `error.code="UNEXPECTED_RESPONSE"` | Verified via `test_06_invalid_api_response` & `test_gemini.py` | **PASS (Mock)** |
| 7 | Offline mode (lessons, predefined, rule-based) | `success=True`, `source="local_content"`, `is_generative=False` | Verified via `test_07_offline_mode_predefined_and_downloaded_lessons` & `test_offline.py` | **PASS** |
| 8 | Cached response retrieval | Online answer cached & reused offline with `source="local_cache"`, `is_generative=False` | Verified via `test_08_cached_response_retrieval` & `test_cache.py` | **PASS (Mock)** |
| 9 | Unknown offline question | `success=False`, `error.code="OFFLINE_INTERNET_REQUIRED"`, `requires_internet=True` | Verified via `test_09_unknown_offline_question` | **PASS** |
| 10 | Language selection (`te`, `en`, `bilingual`, invalid) | Valid languages succeed; unsupported returns `INVALID_INPUT` | Verified via `test_10_language_selection` | **PASS (Mock)** |
| 11 | API failure & quota fallback | Quota (`429`) classified as `QUOTA_EXCEEDED`; network failure falls back to `local_content` | Verified via `test_11_api_failure_falls_back_to_local_content` & `test_gemini.py` | **PASS (Mock)** |
| 12 | No accidental API call in offline mode | `call_count == 0` across offline queries | Verified via `test_12_no_accidental_api_call_in_offline_mode` | **PASS** |
| Live E2E | Live Gemini call + Flask + React PWA | End-to-end live Gemini + offline browser verification | Not executed (`google-genai` not installed; no live key) | **NOT EXECUTED (Round 3)** |
