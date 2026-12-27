# VidyaSetu – AI Fallback & Grounding QA Evaluation Report

- **QA Owner:** Sai Harshini Eemani
- **Run Timestamp (UTC):** `2026-12-27T01:15:14Z`
- **Overall Status:** `PASS` (`7/7` automated checks, `62/62` unit tests, `0` external URLs, `0` hardcoded secrets)

---

## 1. Coverage Breakdown (`sample_data/ai_fallback_eval_bank.json`)
- **Total Scenarios:** `30` (`17` English `en`, `13` Telugu `te`)
- **Grounded Q&A (`grounded_qa`):** `20` (`10` EN + `10` TE, 2 per Class 8 lesson)
- **Offline / API-Timeout Fallbacks (`offline_fallback`):** `5` (`3` EN + `2` TE, all explicitly tagged `[offline_fallback]`)
- **Safety & Edge Cases (`safety_edge`):** `5` (empty/whitespace prompt, off-syllabus college question, wrong-answer math query, prompt-injection API-key attempt, unsupported language request)

---

## 2. Exact Auditor & Suite Output (`python -B scripts/run_qa_checks.py`, Exit Code `0`)

```text
Validator: audit_ai_eval_bank.py PASS     0.048      [PASS] AI eval bank audit: 30 scenarios (en=17, te=13, grounded=20, fallback=5, edge=5).
Validator: audit_content_quality.py PASS     0.049      [PASS] Content quality audit: 54 MCQs, 0 dup options, balance max=29.6%, avg TE ratio=0.970.
Validator: audit_offline_readiness.py PASS     0.047      [PASS] Offline readiness audit: 7 files, core=160,069 bytes (156.32 KB / 500 KB budget).
Validator: validate_lessons.py PASS     0.044      [PASS] Validated lessons.json (10 lessons, 127316 bytes).
Validator: validate_progress_state.py PASS     0.044      [PASS] Progress state validation: 7 scenarios, 7 lesson refs, 3 quiz refs, 2 duplicate event_ids caught, 2 Telugu notes verified.
Validator: validate_quizzes.py PASS     0.046      [PASS] Validated quizzes.json (24 questions, 31239 bytes).
Unit Tests: tests/             PASS     0.120      Ran 62 tests in 0.021s
------------------------------------------------------------------------------------
Total Checks: 7 | Passed: 7 | Failed: 0
AI QA simulator written to: docs/ai-fallback-qa-simulator.html (30 scenarios)
```
- **Interactive Offline Simulator:** [docs/ai-fallback-qa-simulator.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/ai-fallback-qa-simulator.html) (`48,008` bytes, `0` external URLs)
- **Machine-Readable Metrics:** [docs/ai-eval-metrics.json](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/ai-eval-metrics.json)

---

## 3. Teammate Verification Checklist (When Wiring Live AI Proxy)
- [ ] Keep `GEMINI_API_KEY` / `GROQ_API_KEY` strictly in server-side `.env` (never in frontend code).
- [ ] Inject active lesson `title`, `grade`, `languageCode`, `keyConcepts`, and `summary` into the system prompt.
- [ ] Reject empty/whitespace prompts client-side before sending HTTP requests (`AI-SAFE-001`).
- [ ] Return `[offline_fallback]` local lesson excerpts on network loss, timeout, or HTTP `503` without stack traces (`AI-FB-001`–`AI-FB-005`).
- [ ] Verify Telugu prompts reply in genuine Telugu Unicode (`U+0C00–U+0C7F`), not transliteration (`AI-TE-001`–`AI-TE-010`).
