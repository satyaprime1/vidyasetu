# Round 11 Integration Contracts

- **Backend (Boga Sai Charan):** Supplies authorised `curriculum_source` (dict or extracted text), `version`, `is_official`, and lesson/question/activity metadata; persists approved improvement recommendations after human review.
- **Frontend (Nihitha):** Consumes `coverage_report`, `assessment_alignment`, `consistency_audits`, `multilingual_checks`, `improvement_recommendations` (all marked `human_review_required=True`), and `impact_report` from `compare_versions()`.
