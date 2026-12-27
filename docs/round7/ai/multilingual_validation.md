# Multilingual Validation (`ai/quality_engine/multilingual_quality.py`)

- `evaluate_telugu_english_quality()` validates Telugu Unicode script (`\u0c00-\u0c7f`), English text, bilingual presence, curated scientific terminology (`CURATED_TELUGU_SCIENCE_TERMS`), and numeric preservation (`source_numbers`) so fluent-looking translations with dropped numbers or terms are flagged.
