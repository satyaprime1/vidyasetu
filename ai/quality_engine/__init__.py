"""VidyaSetu Round 7 Quality, Multilingual & Regression Engine."""

from ai.quality_engine.benchmark_runner import run_round7_benchmarks
from ai.quality_engine.multilingual_quality import (
    CURATED_TELUGU_SCIENCE_TERMS,
    evaluate_telugu_english_quality,
)
from ai.quality_engine.regression_evaluator import detect_ai_regressions

__all__ = [
    "CURATED_TELUGU_SCIENCE_TERMS",
    "detect_ai_regressions",
    "evaluate_telugu_english_quality",
    "run_round7_benchmarks",
]
