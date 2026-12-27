"""Round 4 repeatable benchmark runner combining dataset eval, consistency, and latency."""

from __future__ import annotations

from typing import Any

from ai.evaluation_runner import run_evaluation_suite
from ai.evaluation.performance_tracker import measure_latency


def run_round4_benchmarks() -> dict[str, Any]:
    """Run Round 4 benchmark datasets and record real observed latency."""

    dataset_summary, elapsed_ms = measure_latency(run_evaluation_suite)
    return {
        "dataset_summary": dataset_summary,
        "elapsed_ms": elapsed_ms,
        "note": "Automated benchmarks use mocked Gemini clients and do not replace human factual review.",
    }
