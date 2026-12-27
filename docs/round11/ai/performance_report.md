# Round 11 Performance Report

Measured on Windows (Python 3.13.9, offline deterministic mode):
- **Class 8 Science End-to-End `CurriculumIntelligenceEngine.analyze()`:** `0.796 ms` (`gemini_called=False`).
- **Version-Aware Cache:** Repeat calls for the same `(version, version_hash, resource_hash)` hit `_analysis_cache` (`cache_hit=True`); changing `version` or content immediately bypasses stale cache (`cache_hit=False`).
