# VidyaSetu Context Engine (`ai/context_manager.py`, `ai/prompt_engine.py`)

**Owner:** Sai Harshini Eemani (AI Development & Quality Assurance)

---

## 1. Learning Context Inputs (`LearningContext`)

- `class_level` (1–12, defaults to `8`)
- `subject`, `chapter`, `lesson_id`, `lesson_content`
- `preferred_language` (`te`, `en`, `bilingual`, `auto`)
- `question_type` (`explanation`, `doubt_clarification`, `step_by_step`, `real_life_example`, `practice_questions`, `revision_notes`, `quiz_feedback`, `chapter_summary`)
- `conversation_history` (trimmed to the most recent `MAX_CONVERSATION_TURNS = 4` turns, 400 chars/turn)
- `learning_progress` (optional summary from backend)

## 2. Grounding & Safety Controls

- **Lesson-First Priority:** Marks `context_mode = "lesson_based"` when `lesson_id` or `lesson_content` is supplied, and `"general"` otherwise.
- **Ambiguity Detection:** `is_ambiguous_question()` returns `CLARIFICATION_NEEDED` for vague single-word queries (e.g., `"explain"`, `"help"`).
- **Relevance Check:** `check_lesson_relevance()` flags questions outside supplied `lesson_content` so the prompt instructs Gemini to state limitations instead of inventing textbook facts.
- **Cache Isolation:** `context_fingerprint()` scopes cache keys by `class_level`, `subject`, `chapter`, `lesson_id`, and `lesson_content`.
