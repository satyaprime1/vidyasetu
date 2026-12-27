# Learner Evidence Timeline & Progress Intelligence Architecture (`Round 7`)

**Module:** `backend/services/learner_timeline_service.py`

## Overview
Extends `learner_evidence_service.py` without duplicating SQLite tables or SQL queries.

## Core Capabilities
1. **Chronological Timeline (`build_learner_timeline`):** Paginated timeline grouped by `YYYY-MM-DD` date (`daily_groups`) with `timeline_span` (`first_event_at`, `latest_event_at`).
2. **Learning Consistency (`compute_learning_consistency`):** Computes `active_learning_days`, `total_window_days`, `activity_frequency_per_week`, `longest_streak_days`, `longest_inactivity_gap_days`, and `inactivity_periods` (>= 3-day gaps). Explicitly distinguishes `"no_recorded_activity"` from `"active_history"`.
3. **Progress Summary (`get_learner_progress_summary`):** Transparently aggregates completed/in-progress lessons, quiz attempts, average quiz score, study sessions/minutes, goal milestones, notes, activity events, and active recommendations.
4. **Topic Learning History (`get_topic_learning_history`):** Groups evidence by `(subject, topic)`, computing `first_quiz_score_percent`, `latest_quiz_score_percent`, `quiz_score_delta`, `strength_classification` (`strong`, `developing`, `needs_attention`, `unassessed`), and traceable `events`.
5. **Period Comparison (`compare_learner_progress_periods`):** Compares `current_period` vs `previous_period` (equal-length preceding window by default, or explicit `compare_start_date`/`compare_end_date`) and returns deterministic deltas.
