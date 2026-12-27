# Round 10 Strategy & Feedback Intelligence Demo (Class 8 Science)

Real execution outputs for a Class 8 Science student (`class8-stu-demo`) preparing for an examination with 60 available study minutes (`offline_mode=True`, `gemini_called=False`):

1. **Learner State:** `Topics tracked: 2, Completed lessons: 0, Misconceptions: 0, High forgetting-risk topics: 0, Outdated topics: 0.`
2. **Simulated Strategies (`simulate_learning_strategies`):**
   - `PLAN_A` (Revision-Focused): `60 min`, `fits_available_schedule=True`, `100.0%` coverage
   - `PLAN_B` (Practice-Focused): `75 min`, `fits_available_schedule=False`, `50.0%` coverage
   - `PLAN_C` (Balanced Learning): `115 min`, `fits_available_schedule=False`, `100.0%` coverage
3. **Student Selection (`select_preferred_strategy`):** Selected `PLAN_A`.
4. **Feasibility Audit & Schedule Optimization (`optimize_learning_schedule`):**
   - `feasible_before=False` → `feasible_after=True`
   - `changes_explained`:
     - `Inserted prerequisite 'Electric Charge' before 'Electric Current'.`
     - `Removed duplicate 'REVISE_PREVIOUS_TOPIC' on 'Electric Current'.`
     - `Deferred 1 lower-priority step(s) to fit 60 available minutes.`
5. **Teacher Correction Memory (`CorrectionMemoryStore`):** Pending correction rejected until approved; after approval by `reviewer-1`, `approved_correction_count=1`.
6. **Model Drift & Regression Monitor (`evaluate_model_drift_and_regression`):** `regression_detected=True` with `factual_accuracy`, `structured_validity_rate`, and `Latency regression: avg 620.0 ms > max 500.0 ms.` warnings.
7. **Offline Resource Prioritisation (`prioritize_offline_resources`):** Top prioritized resource = `PHY_ELEC_CURR` (weak topic `Electric Current` at 20%).
