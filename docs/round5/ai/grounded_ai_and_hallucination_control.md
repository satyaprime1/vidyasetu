# Grounded AI & Hallucination Control (`ai/grounding/`)

`ground_answer_in_lesson(question, response_text, lesson, language)` enforces:
1. Retrieves top-ranked lesson sections via `rank_lesson_matches()`.
2. Classifies responses as `"lesson_supported"`, `"general_knowledge"`, or `"insufficient_content"`.
3. Attaches real `source_references` (`lesson_id`, `title`, relevance `score`) without ever fabricating citations.
4. Returns an explicit `uncertainty_notice` whenever lesson content lacks supporting evidence.
