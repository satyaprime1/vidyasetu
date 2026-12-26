# VidyaSetu – Round 3 QA Report

- **Phase:** Round 3 (2:00 AM – 4:00 AM IST)
- **QA Owner:** Sai Harshini Eemani
- **Run Timestamp (UTC):** `2026-12-26T21:21:30Z`
- **Overall Status:** `PASS` (All validators and 28 unit tests passed; exit code `0`)

## 1. Commands Executed

```powershell
python scripts/validate_quizzes.py
python scripts/run_qa_checks.py
```

## 2. Actual Pass / Fail Summary

### `python scripts/validate_quizzes.py` (Exit Code: `0`)
```text
[PASS] Validated quizzes.json (24 questions, 31280 bytes).
[PASS] All 24 question IDs are unique and reference valid lessons in lessons.json.
[PASS] Languages: en, te | Difficulties: challenging, easy, medium.
```

### `python scripts/run_qa_checks.py` (Exit Code: `0`)
```text
====================================================================================
VIDYASETU AUTOMATED QA RUNBOOK (2026-12-26T21:21:30Z)
====================================================================================
Check Name                     Status   Duration   Details
------------------------------------------------------------------------------------
Validator: validate_lessons.py PASS     0.044      [PASS] Validated lessons.json (10 lessons, 125867 bytes).
Validator: validate_quizzes.py PASS     0.044      [PASS] Validated quizzes.json (24 questions, 31280 bytes).
Unit Tests: tests/             PASS     0.100      Ran 28 tests in 0.014s
------------------------------------------------------------------------------------
Low-Bandwidth Sample Data Sizes:
  - sample_data/lessons.json: 125,867 bytes (122.92 KB) | 10 lessons
  - sample_data/qa_sync_fixtures.json: 4,575 bytes (4.47 KB) | QA sync fixtures
  - sample_data/quizzes.json: 31,280 bytes (30.55 KB) | 24 questions
------------------------------------------------------------------------------------
Total Checks: 3 | Passed: 3 | Failed: 0
Report written to: docs\latest-qa-report.md
```

## 3. Unit Test Breakdown (`28` Tests Passed)
- `tests/test_lesson_data.py` — `7` passed
- `tests/test_quiz_data.py` — `8` passed
- `tests/test_offline_and_sync_contracts.py` — `8` passed
- `tests/test_lesson_and_quiz_contracts.py` — `5` passed
