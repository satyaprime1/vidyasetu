# Curriculum Version Analysis

Implemented in `ai/curriculum_intelligence/curriculum_diff_analyzer.py` (`analyze_curriculum_version_diff`):
- Compares old and new parsed curriculum versions to identify `added_outcomes`, `removed_outcomes`, `modified_outcomes`, and `impact_report` (`affected_lessons`, `affected_assessments`, `affected_activities_and_labs`, `affected_projects`, `affected_multimodal_packages`).
- Preserves old content (`old_content_preserved=True`, `auto_deleted=False`) and avoids assuming changes are official unless `is_official=True`.
