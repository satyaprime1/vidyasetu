# Offline Curriculum Intelligence

Implemented in `ai/curriculum_intelligence/engine.py` (`CurriculumIntelligenceEngine`):
- Runs all parsing, mapping, coverage, assessment alignment, consistency, multilingual, and improvement checks deterministically offline (`offline_mode=True`, `gemini_called=False`, `analysis_origin="local_deterministic_curriculum_engine"`).
- Uses version-aware cache keys `(version, version_hash, resource_hash)` so stale results are never returned after a curriculum version change.
