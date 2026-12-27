# Adaptive Multimodal Learning Studio Architecture (`ai/multimodal_studio/`)

- **Orchestrator:** `AdaptiveMultimodalStudio` (`studio.py`)
- **Modules:**
  - `lesson_transformer.py`: Sanitizes lesson content (`sanitize_untrusted_lesson_text`), extracts grounded simplified/detailed explanations, study notes, step-by-step guides, bilingual terminology (`CURATED_TELUGU_SCIENCE_TERMS`), and accessibility layers.
  - `audio_engine.py`: Provider-independent `TTSProvider` protocol; returns segmented narration scripts with `[pause 1s]` markers and `audio_generated=False` when offline or unconfigured.
  - `visual_engine.py`: Generates validated `ConceptGraph` concept maps with `text_alternative` accessibility descriptions.
  - `diagram_explainer.py`: Explains structured diagram elements or returns explicit `vision_provider_unavailable` / `unclear_image_retry_requested` statuses.
  - `format_selector.py`: Recommends `LEARNING_FORMATS` from explicit student preferences, language, and mastery evidence.
  - `micro_learning.py`: Generates lesson-grounded micro-activities scored via `evaluate_subjective_answer()`.
- **Validation:** Every package is checked via `TrustValidationPipeline` and `evaluate_telugu_english_quality()`.
