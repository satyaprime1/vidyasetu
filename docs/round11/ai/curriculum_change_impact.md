# Curriculum Change Impact (`curriculum_diff_analyzer.py`, `concept_drift_analyzer.py`)

See also [`curriculum_version_analysis.md`](file:///c:/Users/yadav/Downloads/vidyasetu/docs/round11/ai/curriculum_version_analysis.md).

- Compares two curriculum versions (`analyze_curriculum_version_diff`) to identify added, removed, and modified outcomes, plus affected lessons, assessments, activities/labs, projects, and multimodal packages.
- Preserves historical versions (`old_content_preserved=True`, `auto_deleted=False`) and tracks `is_official_change`.
- Paired with `analyze_concept_drift` to flag formula, unit, and definition drift across versions.
