# Assessment Alignment Engine (`assessment_alignment.py`)

See also [`assessment_alignment.md`](file:///c:/Users/yadav/Downloads/vidyasetu/docs/round11/ai/assessment_alignment.md).

- Extends `ai/exam_intelligence/exam_question_selector.py` (`_infer_cognitive_category`) across all 6 `BLOOM_LEVELS` (`Remembering`, `Understanding`, `Applying`, `Analysing`, `Evaluating`, `Creating`).
- Classifies outcomes as `ALIGNED`, `UNASSESSED`, or `MEMORISATION_ONLY_GAP` without fabricating official marking schemes (`blueprint_fabricated=False`).
