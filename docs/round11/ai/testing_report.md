# Round 11 Testing Report

## Core & Advanced Round 11 Test Suites
- **Core Round 11 (`tests/test_round11_curriculum_intelligence.py`):** 6/6 passed.
- **Advanced Round 11 (`tests/test_round11_advanced_curriculum_quality.py`):** 10/10 passed, covering:
  - Pedagogical quality & cognitive load (complex explanations, missing prerequisites, excessive terminology, missing scaffolding, inappropriate examples, dense sections).
  - Concept consistency & drift (authoritative source overriding majority vote, formula/unit contradictions, concept drift, `auto_overwritten=False`).
  - Accessibility & resource equity (complex wording, missing Telugu, missing diagram descriptions, unavailable equipment, offline-only requirements, no disability diagnosis).
  - Outcome transfer coverage (recall-only vs application, duplicate & invalid mapping filtering).
  - Unified `CurriculumIntelligenceEngine` offline execution with mocked `GeminiService._get_client` (`gemini_called=False`).
- **Combined Round 11 Suite (`pytest tests/test_round11_curriculum_intelligence.py tests/test_round11_advanced_curriculum_quality.py -v`):** **16/16 passed** in `0.48s`.

## Full Repository AI Regression Suite
- **Command:** `python -m pytest tests -q`
- **Observed Result:** **211 passed, 46 subtests passed** in `1.74s` (0 failures, 0 errors).
