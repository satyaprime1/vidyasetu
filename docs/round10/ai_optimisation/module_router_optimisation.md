# Module Router Optimisation

Implemented in `ai/orchestrator/module_router.py` (`IntelligentModuleRouter`, `MODULE_CAPABILITIES`):

- **Capability Registry:** Every module declares `module_id`, `supported_actions`, `required_context`, `input_schema`, `output_schema`, `dependencies`, `expected_failures`, `offline_capable`, `timeout_seconds`, and `description`.
- **Output Validation:** `_validate_module_output` verifies non-empty dict outputs and required schema keys before returning results.
- **Failure & Fallback:** Any module exception or invalid output triggers deterministic fallback to `tutor_misconception` with `fallback_used=True` and `primary_error` recorded.
- **Student-Scoped Deduplication:** `_call_cache` is keyed by `(student_scope, module_id, action:topic)` and records `trace_id` and `latency_ms`.
