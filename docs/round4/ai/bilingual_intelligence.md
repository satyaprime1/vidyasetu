# Bilingual Telugu & English Intelligence (`ai/language/`, `ai/terminology_manager.py`)

**Developer:** Satya (AI Development & QA)

## 1. Language Resolution & Consistency (`ai/language_handler.py`)
- Supports `te` (Telugu), `en` (English), `bilingual`, and `auto` (Unicode script detection via `\u0C00-\u0C7F`).
- Explicitly selected language takes priority; `resolve_language()` flags `language_mismatch` and `is_mixed_input` without dropping the user's preferred language.
- `check_output_language_consistency()` verifies Telugu responses contain Telugu script, English responses contain Latin text, and bilingual responses contain both.

## 2. Class 8 Terminology Preservation (`data/educational_terms.json`)
- 25 curated Science, Mathematics, and Social Studies terms with Telugu equivalents and formulas/symbols (`P = F / A`, `i = r`, `6CO2 + 6H2O -> C6H12O6 + 6O2`, `ax + b = c`, `A = l x b`).
- Loaded via `@lru_cache` in `ai/terminology_manager.py` and injected into prompts to prevent literal mistranslations.

## 3. Explanation Styles (`ai/language/advanced_explanation_adapter.py`)
- `simple_te`, `simple_en`, `bilingual`, `step_by_step`, and `example_based`.
