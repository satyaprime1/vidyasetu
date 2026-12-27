# AI Competency Intelligence & Student Skill Passport Architecture (`ai/competency_passport/`)

- **`competency_framework.py`:** Defines 5 measurable competencies (`conceptual_understanding`, `scientific_inquiry`, `practical_application`, `communication_and_teach_back`, `analytical_problem_solving`) and `PROFICIENCY_LEVELS` (`insufficient_evidence`, `emerging`, `developing`, `proficient`, `exemplary`).
- **`evidence_aggregator.py`:** `aggregate_validated_evidence()` maps verified quizzes, subjective/numeric evaluations, mock exams, virtual lab runs, What-If predictions, project milestones/evaluations, oral viva sessions, and teach-back results while rejecting unverified or incomplete records.
- **`mastery_analyzer.py`:** `analyze_competency_mastery()` classifies proficiency respecting `min_evidence_count`, identifies `skill_gaps` and `insufficient_evidence_areas`, and generates explainable `development_recommendations`.
- **`passport_engine.py`:** `CompetencyPassportEngine.generate_passport()` builds the Student Skill Passport offline-first (`gemini_called=False`).
