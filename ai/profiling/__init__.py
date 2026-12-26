"""Learner knowledge profiling and mastery trend modules."""

from .learner_profile import build_learner_profile
from .performance_trend import compute_performance_trend
from .topic_mastery_analyzer import analyze_topic_mastery

__all__ = ["analyze_topic_mastery", "build_learner_profile", "compute_performance_trend"]
