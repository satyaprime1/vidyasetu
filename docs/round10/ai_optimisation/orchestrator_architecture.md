# Round 10 Orchestrator Architecture

Implemented in `ai/orchestrator/` (`LearningJourneyOrchestrator` in `ai/orchestrator/engine.py`):

1. `UnifiedLearnerStateEngine` (`learner_state.py`) — Aggregates observed & predicted state across Retention, Exam, Misconceptions, Project, and Competency Passport.
2. `resolve_recommendation_conflicts` (`conflict_resolver.py`) — Resolves competing engine recommendations or abstains on insufficient evidence.
3. `select_next_best_action` (`action_engine.py`) — Deterministic, policy-driven Next-Best-Action selection.
4. `IntelligentModuleRouter` (`module_router.py`) — Capability-validated, deduplicated, fallback-safe routing to existing AI engines.
5. `build_personal_learning_journey` & `plan_multi_goal_journey` (`journey_planner.py`) — Adaptive single- and multi-goal planning.
6. `evaluate_intervention_effectiveness` (`intervention_intelligence.py`) — 5-tier non-causal outcome evaluation.
7. `JourneyMemoryManager` (`journey_memory.py`) — Storage-agnostic cross-session memory contract.
8. `build_decision_explanation` (`conflict_resolver.py`) — Bilingual (`en`/`te`) student-facing transparency.
