# VidyaSetu Round 7 Study Planning & Revision Scheduling Audit

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Date:** 2026-12-27  

## 1. Purpose
Audit existing study planning, learning goals, study sessions, and revision capabilities in `E:\vidyasetu-saicharan\backend` before implementing the Round 7 **Revision Scheduling, Deterministic Study Plan Generation & Planning Analytics** features.

## 2. Classification of Existing Capabilities

| Capability / Module | Status | Evidence |
|---|---|---|
| Learning Goals (`study_goals`, `learning_goal_milestones`, `learning_goal_history`, `services/learning_goals_service.py`) | Already implemented and tested | Supports create, list, update, pause/resume, milestone tracking, and goal progress history via `/api/insights/student/<student_id>/goals` and `/api/insights/goals/<goal_id>*`. |
| Study Plans & Sessions (`study_plans`, `study_sessions`, `services/study_planner.py`, `routes/study_plans.py`) | Already implemented and tested | Supports plan CRUD, status transitions (`active`, `paused`, `completed`, `archived`), session scheduling, start/pause/resume/complete lifecycle, upcoming sessions, and planner overview. |
| Learner Evidence, Timeline & Reporting (`learner_evidence_service.py`, `learner_timeline_service.py`, `learner_reporting_service.py`) | Already implemented and tested | Provides unified read access, daily timelines, consistency metrics, topic history, and quality validation. |
| **Revision Scheduling Engine (`revision_schedule`, `revision_scheduler_service.py`)** | **Missing** | No persistent `revision_schedule` table or configurable interval scheduling (`[1, 3, 7, 14]`), overdue/upcoming revision tracking, rescheduling conflict protection, or revision frequency tracking exists. |
| **Deterministic Study Plan Generator (`study_plan_generator.py`)** | **Missing** | `study_planner.py` only creates manual plans/sessions; there is no deterministic generator that builds previewable, capacity-bounded study + revision schedules from goals, incomplete lessons, and due revisions. |
| **Study Plan Analytics (`study_plan_analytics_service.py`)** | **Missing** | No unified deterministic analytics service combining goals, study plans, planned vs actual study minutes, overdue tasks/revisions, and topic-level revision frequency. |

## 3. Implementation Decision
Preserve all existing Round 5 `study_planner.py` and `learning_goals_service.py` functionality without duplication. Implement the 3 genuinely missing capabilities (`revision_scheduler_service.py`, `study_plan_generator.py`, `study_plan_analytics_service.py`), add the `revision_schedule` table to `database.py`, and expose 5 clean `/api/v1/students/<student_id>/...` endpoints in `routes/revision_planning.py`.
