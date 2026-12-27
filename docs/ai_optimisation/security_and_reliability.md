# Security, Reliability & Offline Quality

- **Untrusted Lesson Sanitization (`ai/shared.py`):** `sanitize_untrusted_lesson_text()` strips embedded instruction-override lines (`ignore previous instructions`, `system prompt`, `override rules`) before evidence verification in `ai/trust_engine/evidence_verifier.py`.
- **PII Redaction (`ai/shared.py`):** `redact_sensitive_info()` masks emails (`[REDACTED_EMAIL]`) and phone numbers (`[REDACTED_PHONE]`).
- **Student-Scoped Cache Isolation (`ai/reliability/provider_monitor.py`):** `ProviderReliabilityMonitor.execute(..., student_scope=...)` hashes `student_scope::prompt_key` so deduplication never leaks across students.
- **Shared Stopwords (`ai/shared.py`):** Consolidated duplicated `_STOPWORDS` from `subjective_answer_evaluator.py` and `evidence_verifier.py` into `ENGLISH_STOPWORDS` and `extract_content_tokens()`.
- **Prompt Versioning (`ai/shared.py`):** `PROMPT_VERSIONS` tracks template versions for regression auditing.
