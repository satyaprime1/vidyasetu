# Round 1–6 AI Codebase Audit (Pre-Round 7)

**Date:** 2026-12-27  
**Branch:** `Satya` (latest commit: `43c9cce`)  
**Uncommitted Changes Preserved:** `M index.html` (unrelated frontend file; must remain untouched and unstaged).  
**Specification Status:** No official Round 7 specification file (`*round7*`) exists in the repository; Round 7 requirements are treated as proposed enhancements extending Rounds 1–6.

---

## 1. Existing Capability Audit

| Capability | Status | Existing Implementation Evidence | Round 7 Gap / Action Needed |
|---|---|---|---|
| **AI Tutoring & Gemini Integration** | **Implemented (mock-tested)** | `ai/assistant.py`, `ai/gemini_service.py`, `ai/tutor/`. `google-genai` not installed and `GEMINI_API_KEY` unset in this environment. | Add provider reliability wrapper (`ai/reliability/`) with latency tracking, duplicate-request suppression, structured JSON recovery, and rate-limit/timeout fallback metrics without duplicating `GeminiService`. |
| **Knowledge Retrieval & Grounding** | **Partially implemented** | `ai/grounding/source_attribution.py`, `ai/relevance_ranker.py`, `ai/offline_engine.py`. | Add explicit evidence verification (`evidence_verifier.py`), unsupported-claim checking (`claim_checker.py`), and fabricated-reference rejection (`ai/trust_engine/`). |
| **Concept Knowledge Graph & Gap/Retention/Exam Engines** | **Complete & Tested** | `ai/cognitive_engine/`, `ai/retention_engine/`, `ai/exam_intelligence/`. | Integrate Round 7 trust/validation gates around outputs; do not rebuild. |
| **Answer Evaluation & Partial Marking** | **Partially implemented** | `ai/assessment_intelligence/subjective_answer_evaluator.py` (keyword/concept matching + `0.5` partial credit + `ocr_required` check). | Extend (not replace) to support alternative correct answers, mathematical/numeric equivalence, missing-step detection, mark-vs-explanation consistency verification, and human-review escalation (`review_recommender.py`). |
| **Confidence Calibration** | **Complete & Tested** | `ai/assessment_intelligence/confidence_calibration.py`. | Connect into `ai/trust_engine/` for response-level uncertainty assessment and human-review triggering. |
| **Human-in-the-Loop Review** | **Missing** | No structured human-review escalation record exists. | Implement `ai/trust_engine/review_recommender.py` with structured review records for unclear OCR, conflicting sources, ambiguous rubrics, or stage disagreement. |
| **AI Evaluation & Multilingual Quality** | **Partially implemented** | `ai/evaluation/` (`benchmark_runner.py`, `consistency_checker.py`), `ai/language_handler.py`. | Add `ai/quality_engine/` for multi-domain quality scoring (tutor, question paper, answer evaluation, recommendations, Telugu/English bilingual terminology & meaning preservation) and repeatable regression comparison. |
| **Offline AI & Test Suite** | **Complete & Tested** | 25 AI test modules (`134/134` passing via `python -m unittest`). `pytest` not installed. | Maintain strict offline-first parity and add `tests/test_round7_trust_and_quality.py`. |
