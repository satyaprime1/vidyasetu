# Cognitive Load Analysis (`cognitive_load_analyzer.py`)

## Purpose
Computes transparent, grade-calibrated cognitive load metrics on lesson text without claiming to measure student intelligence (`assesses_material_only=True`, `measures_student_ability=False`).

## Configurable Rules (`CognitiveLoadRules`)
Grade thresholds are returned by `get_grade_cognitive_rules(grade)`:
- **Grades <= 6:** `max_avg_sentence_words=14.0`, `max_terminology_density_per_100_words=8.0`, `max_concepts_per_100_words=5.0`, `max_section_words=140`, `max_abstract_without_anchor=0`.
- **Grades 7–8:** `max_avg_sentence_words=18.0`, `max_terminology_density_per_100_words=12.0`, `max_concepts_per_100_words=6.5`, `max_section_words=180`, `max_abstract_without_anchor=1`.
- **Grades >= 9:** `max_avg_sentence_words=22.0`, `max_terminology_density_per_100_words=15.0`, `max_concepts_per_100_words=8.0`, `max_section_words=240`, `max_abstract_without_anchor=2`.

## Complexity Classification
Classifies text as `Low`, `Moderate`, `High`, or `Excessive` based on triggered rule flags (`high_sentence_complexity`, `excessive_technical_terminology`, `excessive_concept_density`, `overly_long_section`, `unanchored_abstract_concepts`).
