"""Prediction-first AI What-If Challenge Engine grounded in Virtual Lab."""

from __future__ import annotations

from typing import Any

from ai.experiential_learning.virtual_lab_engine import run_simulation

_WHAT_IF_SCENARIOS: tuple[dict[str, Any], ...] = (
    {
        "scenario_id": "wif_ohm_double_r",
        "experiment_id": "ohms_law",
        "difficulty": "easy",
        "prompt": "Voltage stays at 6 V, and resistance doubles from 10 ohm to 20 ohm. What happens to the electric current?",
        "baseline_params": {"voltage_v": 6.0, "resistance_ohm": 10.0},
        "modified_params": {"voltage_v": 6.0, "resistance_ohm": 20.0},
        "target_output": "current_a",
        "expected_direction": "decreases",
        "reasoning": "Current is inversely proportional to resistance (I = V / R); doubling R halves I from 0.6 A to 0.3 A.",
    },
    {
        "scenario_id": "wif_ohm_double_v",
        "experiment_id": "ohms_law",
        "difficulty": "medium",
        "prompt": "Resistance stays at 10 ohm, and voltage doubles from 3 V to 6 V. What happens to the electric current?",
        "baseline_params": {"voltage_v": 3.0, "resistance_ohm": 10.0},
        "modified_params": {"voltage_v": 6.0, "resistance_ohm": 10.0},
        "target_output": "current_a",
        "expected_direction": "increases",
        "reasoning": "Current is directly proportional to voltage (I = V / R); doubling V doubles I from 0.3 A to 0.6 A.",
    },
    {
        "scenario_id": "wif_force_double_m",
        "experiment_id": "force_motion",
        "difficulty": "medium",
        "prompt": "Force stays at 20 N, and mass doubles from 2 kg to 4 kg. What happens to acceleration?",
        "baseline_params": {"force_n": 20.0, "mass_kg": 2.0},
        "modified_params": {"force_n": 20.0, "mass_kg": 4.0},
        "target_output": "acceleration_mps2",
        "expected_direction": "decreases",
        "reasoning": "Acceleration a = F / m; doubling mass halves acceleration from 10.0 m/s^2 to 5.0 m/s^2.",
    },
    {
        "scenario_id": "wif_series_vs_parallel",
        "experiment_id": "series_parallel_circuits",
        "difficulty": "hard",
        "prompt": "Two 10 ohm resistors at 6 V are switched from series to parallel. What happens to total current?",
        "baseline_params": {"voltage_v": 6.0, "r1_ohm": 10.0, "r2_ohm": 10.0, "mode": "series"},
        "modified_params": {"voltage_v": 6.0, "r1_ohm": 10.0, "r2_ohm": 10.0, "mode": "parallel"},
        "target_output": "total_current_a",
        "expected_direction": "increases",
        "reasoning": "Parallel connection lowers equivalent resistance from 20 ohm to 5 ohm, increasing current from 0.3 A to 1.2 A.",
    },
)


def generate_what_if_challenge(
    *,
    experiment_id: str | None = None,
    difficulty: str | None = None,
    used_scenario_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Select a non-duplicate what-if prediction scenario."""
    used = set(used_scenario_ids or [])
    for sc in _WHAT_IF_SCENARIOS:
        if sc["scenario_id"] in used:
            continue
        if experiment_id and sc["experiment_id"] != experiment_id:
            continue
        if difficulty and sc["difficulty"] != difficulty.lower():
            continue
        return {"found": True, **sc}
    return {"found": False, "error": "No unused matching what-if scenario available."}


def evaluate_what_if_prediction(
    scenario: dict[str, Any],
    student_prediction: str,
) -> dict[str, Any]:
    """Run deterministic simulation and compare against the student's prediction."""
    base_sim = run_simulation(scenario["experiment_id"], scenario["baseline_params"])
    mod_sim = run_simulation(scenario["experiment_id"], scenario["modified_params"])
    key = scenario["target_output"]

    base_val = base_sim["outputs"][key]
    mod_val = mod_sim["outputs"][key]
    actual_dir = "decreases" if mod_val < base_val else ("increases" if mod_val > base_val else "unchanged")

    pred_lower = (student_prediction or "").lower()
    if actual_dir == "decreases":
        correct = any(w in pred_lower for w in ("decrease", "drop", "half", "halve", "less", "reduce", "smaller", "తగ్గు"))
    elif actual_dir == "increases":
        correct = any(w in pred_lower for w in ("increase", "double", "more", "higher", "rise", "పెరుగు"))
    else:
        correct = "same" in pred_lower or "unchanged" in pred_lower

    return {
        "scenario_id": scenario["scenario_id"],
        "prediction_correct": correct,
        "baseline_output": {key: base_val},
        "simulated_output": {key: mod_val},
        "delta_value": round(mod_val - base_val, 4),
        "actual_direction": actual_dir,
        "scientific_reasoning": scenario["reasoning"],
        "follow_up_recommendation": (
            "Try the next difficulty scenario!"
            if correct
            else f"Review the relationship in {scenario['experiment_id']} and re-run with another value."
        ),
    }
