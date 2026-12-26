# VidyaSetu Offline AI Strategy (`ai_offline_strategy.md`)

**Project:** VidyaSetu – Offline-First AI Learning Companion  
**Owner:** Sai Harshini Eemani (AI Development & Quality Assurance)

---

## 1. Core Principle

VidyaSetu is **offline-first**. Google Gemini is an enhancement for online sessions and **must never block or interrupt** core learning (downloaded lessons, quizzes, notes, and local explanations).

---

## 2. 5-Level Offline Retrieval Priority (`ai/offline_engine.py`)

When `is_online=False` (or when Gemini fails due to timeout, quota, network, or malformed output), `resolve_offline_hierarchy()` executes in strict order:

1. **Level 1 — Exact Cached Answer (`source="local_cache"`):** Matches normalized question + language + response type + subject + lesson ID + context fingerprint.
2. **Level 2 — Relevant Cached Explanation (`source="local_cache"`):** Token-overlap search over unexpired cache entries in the same language, response type, and compatible subject/lesson.
3. **Level 3 — Downloaded Lesson Content (`source="local_content"`):** Searches downloaded lesson titles, summaries, and sections (plus active `lesson_content`).
4. **Level 4 — Predefined & Rule-Based Guides (`source="predefined"` / `"local_content"`):** Curated Class 8 Telugu/English Science summaries and step-by-step Math formula guides.
5. **Level 5 — Clear Offline-Unavailable Notice (`source="none"`):** Returns `OFFLINE_INTERNET_REQUIRED` (`requires_internet=true`) so the UI clearly informs the student without pretending offline fallback is generative AI (`is_generative=false`).

---

## 3. Smart Caching & Invalidation (`ai/cache_manager.py`)

- **Context-Scoped Keys:** Prevents returning stale or mismatched answers when `lesson_id`, `subject`, `language`, or `lesson_content` changes.
- **TTL Expiration:** Entries expire automatically after `DEFAULT_TTL_SECONDS` (7 days).
- **Content-Change Invalidation:** `invalidate_on_lesson_change(lesson_id, new_context_fingerprint)` purges outdated entries when a lesson is updated.
- **Hit/Miss Tracking:** `get_stats()` tracks `hits`, `misses`, `hit_rate_percent`, and `entries` for QA verification.

---

## 4. IndexedDB Coordination (Nihitha)

- Browser-side persistence uses **Nihitha's existing IndexedDB stores** (`src/`), never a competing browser database.
- Downloaded lessons are passed to the assistant via `downloaded_lessons` when offline, and AI responses with `source="gemini"` can be persisted in IndexedDB using `lesson_id`, `language`, and `response_type` keys.
