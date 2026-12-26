# VidyaSetu – Round 3 QA Report

- **Phase:** Round 3 Final Hour (3:00 AM – 4:00 AM IST)
- **QA Owner:** Sai Harshini Eemani
- **Run Timestamp (UTC):** `2026-12-26T21:31:49Z`
- **Quiz Items Validated:** `24` total (`12` English `en`, `12` Telugu `te`)
- **Overall Status:** `PASS` (exit code `0`)

## 1. `python scripts/validate_quizzes.py` (Exit Code: `0`)

```text
[PASS] Validated quizzes.json (24 questions, 31280 bytes).
[PASS] All 24 question IDs are unique and reference valid lessons in lessons.json.
[PASS] Languages: en (12), te (12) | Difficulties: challenging, easy, medium.

Quiz Validation Summary
--------------------------------------------------
Metric                       Result
--------------------------------------------------
Total Questions              24
English (en)                 12
Telugu (te)                  12
Unique IDs & Lesson Refs     PASS
Telugu Unicode (U+0C00-0C7F) PASS
--------------------------------------------------
```

## 2. `python -B -m unittest tests/test_lesson_and_quiz_contracts.py -v` (Exit Code: `0`)

```text
test_case_insensitive_bilingual_search_and_language_filter (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_case_insensitive_bilingual_search_and_language_filter) ... ok
test_duplicate_question_id_in_single_submission_rejected (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_duplicate_question_id_in_single_submission_rejected) ... ok
test_english_and_telugu_items_have_consistent_schemas (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_english_and_telugu_items_have_consistent_schemas) ... ok
test_get_lesson_by_id_found_and_missing_404 (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_get_lesson_by_id_found_and_missing_404) ... ok
test_get_lessons_response_shape (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_get_lessons_response_shape) ... ok
test_quiz_scoring_all_correct_and_all_wrong (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_quiz_scoring_all_correct_and_all_wrong) ... ok
test_quiz_scoring_correct_wrong_unanswered_and_duplicate (tests.test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_quiz_scoring_correct_wrong_unanswered_and_duplicate) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.001s

OK
```

## 3. Full Suite `python scripts/run_qa_checks.py` (Exit Code: `0`)
- `Validator: validate_lessons.py` — `PASS` (`10` lessons, `125,867` bytes)
- `Validator: validate_quizzes.py` — `PASS` (`24` questions, `31,280` bytes)
- `Unit Tests: tests/` — `PASS` (`Ran 30 tests in 0.016s`)

## 4. Verification Checklist (Charan's Lesson API & Nihitha's Reader/Search UI)
- [ ] **Charan – `GET /api/lessons`:** Returns HTTP `200` with all `10` UTF-8 lessons (`5` EN, `5` TE) and supports case-insensitive search.
- [ ] **Charan – `GET /api/lessons/:id`:** Returns HTTP `200` for valid IDs (`SCI-G8-EN-001`, `SCI-G8-TE-001`) and structured `404` JSON for invalid IDs.
- [ ] **Nihitha – Lesson Reader & Search UI:** Search bar filters English and Telugu titles/topics; clicking a lesson renders sections, glossary, and summary.
- [ ] **Nihitha – Telugu Rendering & Offline Mode:** Telugu Unicode (`U+0C00–U+0C7F`) and subscripts (`CO₂`, `H₂O`) render cleanly on mobile (`360px`) and desktop offline.

## 5. Defect Log (5-Row Ready-to-Fill Table)

| Bug ID | Component | Steps to Reproduce | Expected | Actual | Severity | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `BUG-R3-001` | — | — | — | — | — | Charan / Nihitha | Open |
| `BUG-R3-002` | — | — | — | — | — | Charan / Nihitha | Open |
| `BUG-R3-003` | — | — | — | — | — | Charan / Nihitha | Open |
| `BUG-R3-004` | — | — | — | — | — | Charan / Nihitha | Open |
| `BUG-R3-005` | — | — | — | — | — | Charan / Nihitha | Open |

## 6. Blockers Waiting on Teammates
- **Charan (Backend):** `GET /api/lessons` and `GET /api/lessons/:id` endpoints are not yet on branch `Harshini` for live HTTP verification.
- **Nihitha (Frontend):** Lesson list, lesson reader, search bar, and Telugu UI views are not yet on branch `Harshini` for live desktop/mobile viewport verification.
- **Satya (Sync / Storage):** Offline sync endpoint & SQLite persistence are not yet on branch `Harshini` for end-to-end sync verification.
