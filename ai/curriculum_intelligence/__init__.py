"""VidyaSetu Round 11 AI Curriculum Intelligence & Learning Outcome Alignment Engine."""

from ai.curriculum_intelligence.assessment_alignment import BLOOM_LEVELS, analyze_assessment_alignment
from ai.curriculum_intelligence.benchmark import run_curriculum_benchmark
from ai.curriculum_intelligence.content_consistency_auditor import audit_multimodal_curriculum_consistency
from ai.curriculum_intelligence.controlled_content_generator import (
    SUPPORTED_DRAFT_TYPES,
    generate_controlled_curriculum_draft,
)
from ai.curriculum_intelligence.coverage_analyzer import (
    COVERAGE_STATUSES,
    CoverageRules,
    analyze_curriculum_coverage_gaps,
)
from ai.curriculum_intelligence.curriculum_diff_analyzer import analyze_curriculum_version_diff
from ai.curriculum_intelligence.curriculum_parser import parse_curriculum_document
from ai.curriculum_intelligence.engine import CurriculumIntelligenceEngine
from ai.curriculum_intelligence.improvement_recommender import generate_content_improvements
from ai.curriculum_intelligence.multilingual_alignment import (
    run_multilingual_curriculum_benchmark,
    verify_bilingual_outcome_alignment,
)
from ai.curriculum_intelligence.outcome_mapper import map_outcomes_to_resources

__all__ = [
    "BLOOM_LEVELS",
    "COVERAGE_STATUSES",
    "CoverageRules",
    "CurriculumIntelligenceEngine",
    "SUPPORTED_DRAFT_TYPES",
    "analyze_assessment_alignment",
    "analyze_curriculum_coverage_gaps",
    "analyze_curriculum_version_diff",
    "audit_multimodal_curriculum_consistency",
    "generate_content_improvements",
    "generate_controlled_curriculum_draft",
    "map_outcomes_to_resources",
    "parse_curriculum_document",
    "run_curriculum_benchmark",
    "run_multilingual_curriculum_benchmark",
    "verify_bilingual_outcome_alignment",
]
