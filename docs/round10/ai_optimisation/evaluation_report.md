# Evaluation Report

Evaluated using `ai/orchestrator/benchmark.py` (`run_orchestrator_benchmark()`) on 4 clearly labelled synthetic student scenarios:

| Synthetic Scenario | Expected Action | Actual Action | Match | Latency (ms) |
|---|---|---|---|---|
| `synthetic_misconception_student` | `CORRECT_MISCONCEPTION` | `CORRECT_MISCONCEPTION` | Yes | 1.172 |
| `synthetic_prerequisite_gap_student` | `REEXPLAIN_CONCEPT` | `REEXPLAIN_CONCEPT` | Yes | 2.947 |
| `synthetic_cold_start_student` | `STUDY_NEW_CONCEPT` | `STUDY_NEW_CONCEPT` | Yes | 1.212 |
| `synthetic_mastered_student` | `EXPLORE_ADVANCED_CONCEPT` | `EXPLORE_ADVANCED_CONCEPT` | Yes | 1.240 |

- **Orchestrator Accuracy:** `1.00` (4/4)
- **Static Baseline (`STUDY_NEW_CONCEPT`) Accuracy:** `0.25` (1/4)
- **Gemini Calls:** `0`
