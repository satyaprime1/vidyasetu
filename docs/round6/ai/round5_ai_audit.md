# Round 5 AI System Audit (Pre-Round 6)

**Date:** 2026-12-27  
**Branch:** `Satya` (latest commit: `32526ef`, `feat(round5): introduce AI cognitive learning engine`)  
**Scope:** AI Development Only (`ai/`, `tests/`, `docs/`)  
**Specification Status:** No official Round 6 specification file (`*round6*`) exists in the repository; Round 6 requirements are treated as proposed development priorities extending Rounds 1–5.

---

## 1. Existing AI Architecture Classification

| Component / Package | Status | Evidence & Notes | Round 6 Reuse / Extension Plan |
|---|---|---|---|
| **Concept Knowledge Graph** (`ai/cognitive_engine/concept_graph.py`) | **Fully implemented and tested** | `ConceptNode`, `ConceptGraph`, `build_class8_curriculum_graph()`, `extract_concepts_from_lessons()`, cycle detection, `get_prerequisites()`, `get_dependents()`, `get_learning_sequence()`, `find_missing_prerequisites()`. | Reuse directly in `ai/retention_engine/prerequisite_revision.py` for dependency-aware revision ordering without rebuilding or duplicating the graph. |
| **Learner Knowledge State & Profiling** (`ai/profiling/learner_profile.py`, `topic_mastery_analyzer.py`, `performance_trend.py`) | **Fully implemented and tested** | `build_learner_profile(progress_records, quiz_attempts)` produces `topic_profiles`, `completed_lessons`, `incomplete_lessons`, `total_quiz_attempts`, `learning_consistency`. | Compose in `ai/retention_engine/longitudinal_analyzer.py` to add multi-session timestamped history and retention-state classification. |
| **Predictive Learning Gap Engine** (`ai/cognitive_engine/`) | **Fully implemented and tested** | Estimates difficulty risk, confidence, and missing prerequisites using Round 5 cognitive pipeline. | Complement with time-decay forgetting risk and retention prediction in `ai/retention_engine/forgetting_model.py` and `retention_predictor.py`. |
| **Teaching Strategy Selector** (`ai/cognitive_engine/`) | **Fully implemented and tested** | Selects Round 5 teaching strategies for initial instruction. | Extend with dedicated Round 6 revision strategies in `ai/retention_engine/revision_strategy_selector.py`. |
| **Explainable Recommendation & Priority** (`ai/personalisation/`, `ai/learning_intelligence/`) | **Fully implemented and tested** | `generate_learning_path()` and adaptive learning recommendations. | Extend with `ai/retention_engine/revision_scheduler.py` and `learning_priority_engine.py` for spaced-revision scheduling and bounded priority ranking. |
| **Learning Intervention Evaluator** (`ai/learning_intelligence/learning_evaluator.py`) | **Fully implemented and tested** | `classify_mastery_stage()`, `measure_learning_improvement()` (pre/post comparison). | Reuse in `ai/retention_engine/retention_evaluator.py` for longitudinal Initial → Immediate Reassessment → Delayed Reassessment → Retention Evaluation tracking. |
| **Quiz Generation & Question Selection** (`ai/quiz_generator.py`, `ai/assessment/question_selector.py`) | **Fully implemented and tested** | `parse_practice_questions()`, `get_offline_quiz()`, `select_questions_for_learner()` with `assessment_mode` preventing pre-submission answer leakage. | Reuse directly in `ai/retention_engine/active_recall_engine.py` for active recall & retention reassessment quizzes. |
| **Misconception Detection & Correction** (`ai/misconceptions/`) | **Fully implemented and tested** | `detect_misconceptions()`, `generate_corrective_explanation()`, `verify_misconception_corrected()`. | Integrate with `revision_strategy_selector.py` (`MISCONCEPTION_CORRECTION`) when repeated mistakes persist across sessions. |
| **Grounded AI & Offline Intelligence** (`ai/grounding/`, `ai/offline_engine.py`, `ai/offline_assistant.py`, `ai/cache_manager.py`) | **Fully implemented and tested** | Zero Gemini calls in offline mode; local lesson retrieval and cached fallback. | Maintain strict offline-first parity in `RetentionIntelligenceEngine` (deterministic, Gemini-independent). |
| **Gemini Integration** (`ai/gemini_service.py`, `ai/assistant.py`) | **Implemented (mock-tested)** | Live `google-genai` SDK is not installed and `GEMINI_API_KEY` is unset in this environment; all unit tests mock Gemini calls. | Keep Round 6 retention & scheduling engine 100% deterministic and functional without Gemini. |
| **AI Evaluation & Test Suite** (`tests/test_*.py`) | **Fully implemented and tested** | 22 AI test modules pass (`113/113` via `python -m unittest`). Note: `tests/test_backend_api.py` and `tests/test_backend_sync_db.py` fail import on branch `Satya` because `backend/` is not on this branch. | Add `tests/test_round6_retention_engine.py` and `ai/retention_engine/evaluation.py` for chronological retention evaluation. |

---

## 2. Gaps Identified for Round 6

1. **No Longitudinal Timestamped Retention State:** Existing profiling aggregates accuracy but does not classify concepts into `newly_learned`, `currently_understood`, `retention_decline`, `requires_reassessment`, and `insufficient_evidence` across time gaps.
2. **No Forgetting Risk / Retention Prediction:** No exponential decay or difficulty/mistake-adjusted retention model exists to estimate forgetting probability over days elapsed.
3. **No Spaced-Revision Scheduler:** No deterministic SM-2-inspired spaced-revision scheduler with due dates, intervals, priority, or duplicate-recommendation suppression.
4. **No Delayed Retention Reassessment Tracking:** `measure_learning_improvement()` handles pre/post pairs, but lacks multi-stage longitudinal retention tracking (`initial` → `immediate_reassessment` → `delayed_reassessment` → `retention_evaluation`).
5. **No Bounded Next-Action Priority Engine:** No unified ranker that merges retention risk, overdue revisions, missing prerequisites, and new lessons while capping simultaneous recommendations.
