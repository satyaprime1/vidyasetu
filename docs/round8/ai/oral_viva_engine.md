# Oral Viva & Teach-Back Intelligence (`ai/oral_assessment/`)

- `speech_input_adapter.py`: Pluggable `SpeechTranscriber` protocol; returns `speech_provider_unavailable` when offline or unconfigured and never retains raw audio (`raw_audio_retained=False`).
- `oral_viva_engine.py`: `conduct_oral_viva_turn()` evaluates conceptual understanding via `evaluate_subjective_answer()` (never accent) and asks targeted follow-up questions in Telugu or English.
- `teach_back_analyzer.py`: `evaluate_teach_back()` classifies `strong`, `partial`, or `needs_relearning` based on concept coverage and example usage rather than word-count fluency.
