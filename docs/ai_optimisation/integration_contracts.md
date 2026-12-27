# Unified AI Integration Contracts

- **Primary Snapshot Entrypoint:** `from ai import UnifiedLearnerIntelligence` -> `UnifiedLearnerIntelligence().build_student_snapshot(...)`
- **Security Helpers:** `sanitize_untrusted_lesson_text()`, `redact_sensitive_info()`
- **Provider Reliability:** `ProviderReliabilityMonitor().execute(prompt_key, fn, student_scope=student_id, offline_mode=...)`
- **Backend / Frontend Boundary:** No Flask routes, SQLite schemas, or React components were modified.
