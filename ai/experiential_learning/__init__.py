"""VidyaSetu Round 8 Experiential Learning (Virtual Lab & What-If Challenges)."""

from ai.experiential_learning.guided_lab_runner import run_guided_experiment
from ai.experiential_learning.simulation_registry import (
    SIMULATION_SPECS,
    validate_simulation_params,
)
from ai.experiential_learning.virtual_lab_engine import run_simulation
from ai.experiential_learning.what_if_generator import (
    evaluate_what_if_prediction,
    generate_what_if_challenge,
)

__all__ = [
    "SIMULATION_SPECS",
    "evaluate_what_if_prediction",
    "generate_what_if_challenge",
    "run_guided_experiment",
    "run_simulation",
    "validate_simulation_params",
]
