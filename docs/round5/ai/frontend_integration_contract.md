# Frontend Integration Contract (For Nihitha)

- **Tutor & Context:** Pass selected `language` (`te` | `en` | `bilingual` | `auto`), `lesson_id`, `lesson_content`, `is_online`, and IndexedDB `downloaded_lessons`.
- **Offline Source Badges:** Render `source` honestly (`gemini` = Live AI, `local_cache` = Cached Offline, `local_content` = Downloaded Lesson/Guide, `predefined` = Offline Summary). Never label offline responses as Gemini AI.
- **Guided Sessions:** Display `verification_question` and send student reply back to `InteractiveTeachingEngine.step(...)`.
- **Assessment Mode:** Never display `correct_answer` or `explanation` before quiz submission (`assessment_mode=true`).
