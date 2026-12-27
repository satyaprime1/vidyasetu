"""Multi-trial guided virtual lab experiments with deterministic trend evaluation."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer
from ai.experiential_learning.virtual_lab_engine import run_simulation

_GUIDED_EXPERIMENTS: dict[str, dict[str, Any]] = {
    "ohms_law": {
        "title": "Investigate Resistance vs. Current at Constant 6V",
        "trials": [
            {"voltage_v": 6.0, "resistance_ohm": 5.0},
            {"voltage_v": 6.0, "resistance_ohm": 10.0},
            {"voltage_v": 6.0, "resistance_ohm": 20.0},
        ],
        "expected_concepts": ["current", "decreases", "resistance"],
        "prompt": "Run the 3 trials and explain how current changes as resistance increases from 5 ohm to 20 ohm.",
    },
    "force_motion": {
        "title": "Investigate Mass vs. Acceleration at Constant 20N Force",
        "trials": [
            {"force_n": 20.0, "mass_kg": 2.0},
            {"force_n": 20.0, "mass_kg": 4.0},
            {"force_n": 20.0, "mass_kg": 8.0},
        ],
        "expected_concepts": ["acceleration", "decreases", "mass"],
        "prompt": "Run the 3 trials and explain how acceleration changes as mass increases from 2 kg to 8 kg.",
    },
    "speed_distance_time": {
        "title": "Investigate Time vs. Speed for 100m Distance",
        "trials": [
            {"distance_m": 100.0, "time_s": 5.0},
            {"distance_m": 100.0, "time_s": 10.0},
            {"distance_m": 100.0, "time_s": 20.0},
        ],
        "expected_concepts": ["speed", "decreases", "time"],
        "prompt": "Run the 3 trials and explain how speed changes when travel time increases for the same 100 m.",
    },
}


def run_guided_experiment(
    experiment_id: str,
    *,
    student_conclusion: str | None = None,
) -> dict[str, Any]:
    """Execute deterministic multi-trial lab runs and evaluate the student's conclusion."""
    template = _GUIDED_EXPERIMENTS.get(experiment_id)
    if template is None:
        return {"ok": False, "error": f"No guided experiment template for '{experiment_id}'."}

    trial_results = [run_simulation(experiment_id, params) for params in template["trials"]]

    evaluation = None
    passed = False
    if student_conclusion is not None:
        evaluation = evaluate_subjective_answer(
            question=template["prompt"],
            student_answer=student_conclusion,
            key_concepts=template["expected_concepts"],
            max_marks=3.0,
        )
        passed = float(evaluation.get("concept_coverage") or 0.0) >= 0.66

    return {
        "ok": True,
        "experiment_id": experiment_id,
        "title": template["title"],
        "prompt": template["prompt"],
        "trial_count": len(trial_results),
        "trials": [
            {"inputs": r["inputs"], "outputs": r["outputs"]}
            for r in trial_results
            if r.get("ok")
        ],
        "evaluation": evaluation,
        "passed": passed,
        "gemini_called": False,
        "source": "local_guided_virtual_lab",
    }
