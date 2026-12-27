# Assessment Alignment

Implemented in `ai/curriculum_intelligence/assessment_alignment.py` (`analyze_assessment_alignment`):
- Reuses `_infer_cognitive_category` (`ai/exam_intelligence/exam_question_selector.py`) and maps questions across Bloom's 6 levels (`Remembering`, `Understanding`, `Applying`, `Analysing`, `Evaluating`, `Creating`).
- Flags `MEMORISATION_ONLY_GAP` when an application/higher-order outcome is only tested with recall/understanding questions, without inventing official blueprints (`blueprint_fabricated=False`).
