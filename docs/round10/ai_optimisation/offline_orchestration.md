# Offline Orchestration

Implemented across `ai/orchestrator/engine.py` and `ai/orchestrator/module_router.py`:

- When `offline_mode=True`: `gemini_called` is always `False`, `decision_origin="local_deterministic_orchestrator"`, `unavailable_modules` lists `["gemini_online_tutor"]`, and eligible decisions are recorded in `queued_outcomes`.
- Supports local learner-state aggregation, deterministic action selection, local `ConceptGraph` traversal, cached journeys, local virtual lab/tutor/retention execution, and journey resumption via `JourneyMemoryManager`.
