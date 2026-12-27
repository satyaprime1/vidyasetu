"""VidyaSetu Round 11 AI Curriculum Intelligence & Learning Outcome Alignment Engine."""

from ai.curriculum_intelligence.accessibility_auditor import audit_curriculum_accessibility
from ai.curriculum_intelligence.assessment_alignment import BLOOM_LEVELS, analyze_assessment_alignment
from ai.curriculum_intelligence.benchmark import run_advanced_curriculum_benchmark, run_curriculum_benchmark
from ai.curriculum_intelligence.cognitive_load_analyzer import (
    CognitiveLoadRules,
    analyze_cognitive_load,
    get_grade_cognitive_rules,
)
from ai.curriculum_intelligence.concept_consistency_detector import (
    SUPPORTED_RESOURCE_TYPES,
    detect_concept_consistency,
)
from ai.curriculum_intelligence.concept_drift_analyzer import analyze_concept_drift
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
from ai.curriculum_intelligence.outcome_transfer_analyzer import analyze_outcome_transfer_coverage
from ai.curriculum_intelligence.pedagogical_quality_auditor import audit_pedagogical_quality
from ai.curriculum_intelligence.pedagogical_recommendation_engine import build_pedagogical_recommendations
from ai.curriculum_intelligence.resource_equity_analyzer import analyze_resource_equity

__all__ = [
    "BLOOM_LEVELS",
    "COVERAGE_STATUSES",
    "CognitiveLoadRules",
    "CoverageRules",
    "CurriculumIntelligenceEngine",
    "SUPPORTED_DRAFT_TYPES",
    "SUPPORTED_RESOURCE_TYPES",
    "analyze_cognitive_load",
    "analyze_concept_drift",
    "analyze_assessment_alignment",
    "analyze_curriculum_coverage_gaps",
    "analyze_curriculum_version_diff",
    "analyze_outcome_transfer_coverage",
    "analyze_resource_equity",
    "audit_curriculum_accessibility",
    "audit_multimodal_curriculum_consistency",
    "audit_pedagogical_quality",
    "build_pedagogical_recommendations",
    "detect_concept_consistency",
    "generate_content_improvements",
    "generate_controlled_curriculum_draft",
    "get_grade_cognitive_rules",
    "map_outcomes_to_resources",
    "parse_curriculum_document",
    "run_advanced_curriculum_benchmark",
    "run_curriculum_benchmark",
    "run_multilingual_curriculum_benchmark",
    "verify_bilingual_outcome_alignment",
]
