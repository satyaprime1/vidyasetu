# Round 10 — VidyaSetu AI Learning Journey Orchestrator

**Date:** 2026-12-27  
**Package:** `ai/orchestrator/`  
**Tests:** `tests/test_round10_orchestrator.py` (7/7 passing; 189/189 total repository tests passing)

---

## Architecture Overview

| Feature | Module | Key Symbols |
|---|---|---|
| **A. Unified Learner State Engine** | `ai/orchestrator/learner_state.py` | `UnifiedLearnerStateEngine` — aggregates Retention, Exam, Misconception, Project, and Competency Passport states without duplicating profiles; separates `observed` vs `predicted`, tracks timestamps, flags outdated/insufficient evidence, and resolves conflicting updates. |
| **B. Next-Best-Learning-Action Engine** | `ai/orchestrator/action_engine.py` | `NEXT_BEST_ACTIONS`, `score_candidate_actions`, `select_next_best_action` — deterministic, rule-and-score-based selection across all 11 learning actions without LLM decisioning. |
| **C. Intelligent AI Module Router** | `ai/orchestrator/module_router.py` | `MODULE_CAPABILITIES`, `IntelligentModuleRouter` — validates module availability (including offline mode), checks context contracts, deduplicates repeated calls, records selection rationale, and provides deterministic fallback on failure. |
| **D. Dynamic Personal Learning Journey** | `ai/orchestrator/journey_planner.py` | `build_personal_learning_journey`, `adapt_learning_journey` — builds prerequisite-ordered multi-step journeys, skips unnecessary revision for mastered concepts, and adapts dynamically on struggle. |
| **E. Intervention Effectiveness Intelligence** | `ai/orchestrator/intervention_intelligence.py` | `evaluate_intervention_effectiveness` — compares comparable assessments only, classifies `effective` / `ineffective` / `inconclusive` / `insufficient_evidence`, and sets `causation_claimed=False`. |
| **F. Multi-Goal Learning Planner** | `ai/orchestrator/journey_planner.py` | `plan_multi_goal_journey` — prioritizes multiple student goals by importance, gaps, retention risk, prerequisites, and resource availability while remaining student-controllable. |
| **G & J. Conflict Resolution & Explainability** | `ai/orchestrator/conflict_resolver.py` | `resolve_recommendation_conflicts`, `build_decision_explanation` — resolves competing engine recommendations with configurable priorities, abstains on insufficient evidence, preserves alternatives, and outputs evidence-grounded explanations. |
| **H. Learning Journey Memory** | `ai/orchestrator/journey_memory.py` | `JourneyMemoryManager` — storage-agnostic application interface for cross-session journey resumption, duplicate prevention, and privacy/retention rules. |
| **I. Offline Learning Journey Orchestration** | `ai/orchestrator/engine.py` | `LearningJourneyOrchestrator` — coordinates Features A–J offline-first (`gemini_called=False`), reports unavailable online modules, and queues eligible outcomes. |
