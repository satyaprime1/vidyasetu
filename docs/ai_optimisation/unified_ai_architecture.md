# Unified VidyaSetu AI Architecture

All Rounds 1–7 capabilities are connected through shared primitives and a single non-duplicating orchestration facade:

1. **Shared Core (`ai/shared.py`):**
   - `ENGLISH_STOPWORDS`, `extract_content_tokens()` (reused by `subjective_answer_evaluator.py` and `evidence_verifier.py`).
   - `sanitize_untrusted_lesson_text()` (strips prompt-injection directives from uploaded educational documents).
   - `redact_sensitive_info()` (masks emails/phone numbers before logging or returning diagnostics).
   - `PROMPT_VERSIONS` (version registry for regression tracking).
2. **Reliability Layer (`ai/reliability/provider_monitor.py`):**
   - Student-scoped duplicate suppression (`student_scope`), latency tracking, timeout/rate-limit handling, offline fallback.
3. **Unified Learner Intelligence (`ai/unified_intelligence.py`):**
   - `UnifiedLearnerIntelligence.build_student_snapshot()` composes `RetentionIntelligenceEngine`, `ExamReadinessEngine`, `AssessmentIntelligenceEngine`, and `ProjectMentorEngine` while strictly separating `observed_performance`, `estimated_knowledge`, `predicted_risk`, `model_confidence`, and `insufficient_evidence`.
