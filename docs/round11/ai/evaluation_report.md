# Round 11 Evaluation Report

## Core Round 11 Benchmarks
- **Bilingual Curriculum Benchmark (`run_multilingual_curriculum_benchmark()`):** `1.00` accuracy (3/3 curated Telugu-English cases, catching mismatched Telugu scientific terminology).
- **Class 8 Science Demo Evaluation:** Detected `PARTIALLY_COVERED` outcomes, missing `Electric Charge` prerequisite, `MEMORISATION_ONLY_GAP` on `LO-ELEC-1`, Telugu script absence, and version-diff impacts on `PHY_ELEC`, `Q1`, and `ohms_law`.

## Advanced Features Benchmark (`run_advanced_curriculum_benchmark()`)
Evaluated on the manually reviewed `manually_reviewed_class8_electricity_v1` dataset (`distinguishes_auto_vs_verified=True`, `offline_gemini_calls=0`, `latency_ms=2.98`):

- **Pedagogical Quality (Lesson `L_OHM_DENSE`):**
  - Manually verified expected issues: `excessive_technical_terminology`, `inappropriate_example_difficulty`, `missing_prerequisite_explanation`, `missing_scaffolding`.
  - Auto-detected issues: `excessive_information_density`, `excessive_technical_terminology`, `inappropriate_example_difficulty`, `missing_prerequisite_explanation`, `missing_scaffolding`.
  - Measured Precision: `0.80` | Measured Recall: `1.00`.
- **Concept Consistency (`TB_AUTH` vs `NOTES_WRONG`):**
  - Manually verified expected: `inconsistent_units`, `incorrect_formula`.
  - Auto-detected: `inconsistent_units`, `incorrect_formula` (`2/2` matched).
- **Accessibility & Resource Equity:**
  - Accessibility matched `3/3` manually verified issues (`complex_wording_or_terminology`, `missing_diagram_description`, `missing_telugu_explanation`), plus additional `incomplete_definition` and `insufficient_alternative_explanations` flags.
  - Resource equity detected `unavailable_equipment` and `requires_continuous_internet`.
- **Outcome Transfer Coverage (`LO-OHM`):**
  - Correctly flagged `recall_only_detected=True` and recommended `numerical_problem`, `real_world_scenario`, `virtual_experiment`, and `practical_project` additions.
- **Source-Reference Correctness:** `True` (all generated findings carry traceable `source_ref` identifiers).
