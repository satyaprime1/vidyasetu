# Offline Resource Prioritisation

Implemented in `ai/resource_optimization/resource_prioritizer.py` (`prioritize_offline_resources`):
- Scores and ranks available offline resources by weak topics, forgetting risk, upcoming journey steps, student goals, prerequisites, and cache status.
- Prevents duplicate resources and reports `missing_resources` without implementing frontend/backend storage.
