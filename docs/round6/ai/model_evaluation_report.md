# Round 6 Retention Model Evaluation Report

**Evaluator:** `ai/retention_engine/evaluation.py` (`evaluate_retention_models`)  
**Dataset:** Labelled synthetic longitudinal dataset (`dataset_type="synthetic_chronological_split"`, `sample_count=10`, `threshold=0.5`) designed to prevent future-attempt leakage.  
*Note: Synthetic dataset is explicitly used because production student longitudinal logs are not yet populated in this branch.*

## Observed Comparison Results

| Model | Accuracy | Brier Score (lower is better) |
|---|---|---|
| Baseline (`time_only_exponential_decay`, 7-day half-life) | **0.600** (60.0%) | **0.2135** |
| Adjusted (`adjusted_sm2_decay`, accuracy + revisions + mistakes + difficulty) | **1.000** (100.0%) | **0.0434** |

## Interpretation

- The time-only baseline treats all concepts identically regardless of prior accuracy, successful revisions, or repeated mistakes, causing misclassifications on well-revised concepts after 9–14 days and on weak concepts after short gaps.
- The adjusted SM-2-inspired decay model scales memory stability with initial accuracy, successful revisions, difficulty, and repeated-mistake damping, improving chronological retention prediction accuracy from `0.600` to `1.000` and reducing Brier score from `0.2135` to `0.0434` on the synthetic benchmark.
