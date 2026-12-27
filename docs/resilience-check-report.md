# VidyaSetu – QA Mutation & Resilience Report

- **Generated (UTC):** `2026-12-27T01:31:46Z`
- **Overall Result:** `PASS` (`8/8` mutation checks passed)
- **Safety:** All faults injected inside isolated `tempfile` directories; real `sample_data/` files never modified.

| Fault ID | Fault Injected | Validator Tested | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| `MUT-00` | Clean baseline data (no fault) | `validate_lessons + validate_quizzes` | Both return True (PASS) | **PASS** |
| `MUT-01` | Duplicate lessonId injection | `validate_lessons.py` | Rejected (False) | **PASS** |
| `MUT-02` | Duplicate questionId injection | `validate_quizzes.py` | Rejected (False) | **PASS** |
| `MUT-03` | Missing required 'summary' field | `validate_lessons.py` | Rejected (False) | **PASS** |
| `MUT-04` | Empty option & mismatched correctAnswer | `validate_quizzes.py` | Rejected (False) | **PASS** |
| `MUT-05` | Transliterated English replacing Telugu Unicode | `validate_lessons.py` | Rejected (False) | **PASS** |
| `MUT-06` | External https:// CDN URL injection (JSON & HTML) | `validate_lessons + audit_a11y_and_performance` | Both rejected | **PASS** |
| `MUT-07` | Truncated / malformed JSON syntax | `validate_lessons + validate_quizzes` | Clean rejection, no traceback | **PASS** |
