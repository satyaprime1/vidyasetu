# Learning Strategy Simulator

Implemented in `ai/learning_strategy/strategy_simulator.py`:
- Generates `PLAN_A` (Revision-Focused), `PLAN_B` (Practice-Focused), and `PLAN_C` (Balanced Learning).
- Computes deterministic workload, syllabus coverage, prerequisite sequence, missing prerequisites, and schedule conflicts without fabricating exam score predictions (`score_prediction_fabricated=False`).
- Supports `select_preferred_strategy(simulation, selected_plan_id)` for student choice.
