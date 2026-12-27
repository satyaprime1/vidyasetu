# Round 11 Integration Contracts

## Team Boundaries
- **Satya (AI Engineer):** Pedagogical auditing, cognitive load analysis, cross-resource concept consistency & drift detection, accessibility & resource equity auditing, outcome transfer coverage analysis, and unified human-reviewed recommendations.
- **Boga Sai Charan (Backend):** Supplies approved `curriculum_source` (dict or extracted text), `version`, `is_official` / `is_authoritative` flags, lesson/question/activity/project metadata, `cross_resources`, `previous_resources`, and explicit environment constraints (`available_resources`, `unavailable_resources`, `max_budget`, `offline_only`). Persists approved improvements only after human review.
- **Nihitha (Frontend):** Consumes structured outputs from `CurriculumIntelligenceEngine.analyze()`:
  - Core: `coverage_report`, `assessment_alignment`, `consistency_audits`, `multilingual_checks`, `improvement_recommendations`, `impact_report`
  - Advanced: `pedagogical_quality_audit`, `cross_resource_consistency`, `concept_drift`, `accessibility_audit`, `resource_equity`, `outcome_transfer_coverage`, `pedagogical_recommendations` (all with `human_review_required=True`, `auto_published=False`).
