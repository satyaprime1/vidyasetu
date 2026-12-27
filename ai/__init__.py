"""VidyaSetu hybrid offline-first, context-aware, adaptive AI module."""

from .adaptive_engine import analyze_student_performance
from .analytics import analyze_learning_session
from .assessment import analyze_submission_feedback, evaluate_mastery, plan_assessment
from .assistant import VidyaSetuAssistant, ask_assistant
from .cache_manager import AIResponseCache, DEFAULT_TTL_SECONDS, build_cache_key
from .cognitive_engine import (
    CognitiveAIEngine,
    ConceptGraph,
    ConceptNode,
    TEACHING_STRATEGIES,
    build_class8_curriculum_graph,
    evaluate_intervention,
    extract_concepts_from_lessons,
    generate_explainable_recommendations,
    predict_learning_gaps,
    select_teaching_strategy,
)
from .config import AIConfig, get_ai_config
from .context_manager import (
    LearningContext,
    MAX_CONVERSATION_TURNS,
    build_context_from_dict,
    check_lesson_relevance,
    is_ambiguous_question,
    trim_conversation_history,
)
from .evaluator import REPRESENTATIVE_BENCHMARK_QUESTIONS, evaluate_ai_response
from .evaluation import (
    check_repeated_consistency,
    evaluate_gap_predictor,
    evaluate_round4_response,
    measure_latency,
    run_round4_benchmarks,
)
from .evaluation_runner import run_evaluation_suite
from .gemini_service import GeminiResult, GeminiService
from .grounding import ground_answer_in_lesson
from .language import adapt_explanation_style
from .language_handler import (
    LanguageResolution,
    check_output_language_consistency,
    detect_language,
    resolve_language,
)
from .learning_intelligence import (
    LearningIntelligenceEngine,
    classify_mastery_stage,
    generate_diagnostic_assessment,
    measure_learning_improvement,
)
from .misconceptions import (
    analyze_error_patterns,
    detect_misconceptions,
    generate_corrective_explanation,
    verify_misconception_corrected,
)
from .offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)
from .offline_engine import resolve_offline_hierarchy
from .personalisation import generate_learning_path, generate_offline_revision_notes
from .profiling import analyze_topic_mastery, build_learner_profile, compute_performance_trend
from .relevance_ranker import rank_lesson_matches
from .safety_checker import check_grounding_risk, check_input_safety
from .terminology_manager import (
    find_matching_terms,
    format_terminology_hint,
    load_educational_terms,
)
from .tutor import GuidedLearningEngine
from .prompt_engine import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)
from .quiz_generator import (
    build_adaptive_quiz_prompt,
    get_offline_quiz,
    grade_quiz_attempt,
    parse_practice_questions,
    recommend_revision_topics,
)
from .response_handler import (
    AIResponse,
    build_error_response,
    build_success_response,
    classify_gemini_exception,
)
from .response_validator import (
    parse_json_strict,
    validate_ai_response_payload,
    validate_concept_explanation,
    validate_mcq_list,
    validate_revision_notes,
    validate_step_by_step,
)

from .assessment_intelligence import (
    AssessmentIntelligenceEngine,
    analyze_confidence_calibration,
    analyze_question_paper_coverage,
    classify_question_difficulty,
    classify_question_topic,
    evaluate_subjective_answer,
    normalize_confidence,
    normalize_student_answer_text,
    parse_question_paper,
)
from .exam_intelligence import (
    COGNITIVE_CATEGORIES,
    COVERAGE_STATUSES,
    DEFAULT_CLASS8_SCIENCE_SYLLABUS,
    ExamReadinessEngine,
    analyze_mock_exam_performance,
    analyze_syllabus,
    analyze_syllabus_coverage,
    baseline_coverage_readiness,
    build_combined_local_question_pool,
    evaluate_exam_readiness,
    explain_readiness_gaps,
    generate_exam_blueprint,
    generate_mock_exam,
    generate_preparation_plan,
    select_exam_questions,
)
from .exam_intelligence.evaluation import evaluate_readiness_calibration
from .quality_engine import (
    CURATED_TELUGU_SCIENCE_TERMS,
    detect_ai_regressions,
    evaluate_telugu_english_quality,
    run_round7_benchmarks,
)
from .reliability import (
    ProviderReliabilityMonitor,
    recover_structured_json,
)
from .retention_engine import (
    LONGITUDINAL_STATES,
    REVISION_STRATEGIES,
    RetentionIntelligenceEngine,
    adjusted_retention_probability,
    analyze_longitudinal_history,
    baseline_exponential_decay,
    evaluate_active_recall,
    evaluate_long_term_retention,
    generate_active_recall_set,
    generate_revision_schedule,
    plan_prerequisite_aware_revision,
    predict_concept_retention,
    predict_retention_for_profile,
    rank_learning_priorities,
    select_revision_strategy,
)
from .retention_engine.evaluation import evaluate_retention_models

from .trust_engine import (
    TrustValidationPipeline,
    VALID_RESPONSE_TYPES,
    check_marking_consistency,
    check_response_consistency,
    detect_unsupported_claims,
    evaluate_review_need,
    verify_evidence_grounding,
)

__all__ = [
    "AIConfig",
    "AIResponse",
    "AIResponseCache",
    "AssessmentIntelligenceEngine",
    "COGNITIVE_CATEGORIES",
    "COVERAGE_STATUSES",
    "CURATED_TELUGU_SCIENCE_TERMS",
    "CognitiveAIEngine",
    "ConceptGraph",
    "ConceptNode",
    "DEFAULT_CLASS8_SCIENCE_SYLLABUS",
    "DEFAULT_TTL_SECONDS",
    "ExamReadinessEngine",
    "GeminiResult",
    "GeminiService",
    "GuidedLearningEngine",
    "LanguageResolution",
    "LearningContext",
    "LearningIntelligenceEngine",
    "LONGITUDINAL_STATES",
    "MAX_CONVERSATION_TURNS",
    "PROMPT_TYPES",
    "ProviderReliabilityMonitor",
    "REPRESENTATIVE_BENCHMARK_QUESTIONS",
    "REVISION_STRATEGIES",
    "RetentionIntelligenceEngine",
    "SUPPORTED_LANGUAGES",
    "TEACHING_STRATEGIES",
    "TrustValidationPipeline",
    "VALID_RESPONSE_TYPES",
    "VidyaSetuAssistant",
    "adapt_explanation_style",
    "adjusted_retention_probability",
    "analyze_confidence_calibration",
    "analyze_error_patterns",
    "analyze_learning_session",
    "analyze_longitudinal_history",
    "analyze_mock_exam_performance",
    "analyze_question_paper_coverage",
    "analyze_student_performance",
    "analyze_submission_feedback",
    "analyze_syllabus",
    "analyze_syllabus_coverage",
    "analyze_topic_mastery",
    "ask_assistant",
    "baseline_coverage_readiness",
    "baseline_exponential_decay",
    "build_adaptive_quiz_prompt",
    "build_cache_key",
    "build_class8_curriculum_graph",
    "build_combined_local_question_pool",
    "build_context_from_dict",
    "build_error_response",
    "build_learner_profile",
    "build_prompt",
    "build_success_response",
    "check_grounding_risk",
    "check_input_safety",
    "check_lesson_relevance",
    "check_marking_consistency",
    "check_output_language_consistency",
    "check_repeated_consistency",
    "check_response_consistency",
    "classify_gemini_exception",
    "classify_mastery_stage",
    "classify_question_difficulty",
    "classify_question_topic",
    "compute_performance_trend",
    "detect_language",
    "detect_misconceptions",
    "detect_unsupported_claims",
    "detect_ai_regressions",
    "evaluate_active_recall",
    "evaluate_ai_response",
    "evaluate_exam_readiness",
    "evaluate_gap_predictor",
    "evaluate_intervention",
    "evaluate_long_term_retention",
    "evaluate_mastery",
    "evaluate_readiness_calibration",
    "evaluate_retention_models",
    "evaluate_review_need",
    "evaluate_round4_response",
    "evaluate_subjective_answer",
    "evaluate_telugu_english_quality",
    "explain_readiness_gaps",
    "extract_concepts_from_lessons",
    "find_matching_terms",
    "find_predefined_explanation",
    "format_terminology_hint",
    "generate_active_recall_set",
    "generate_corrective_explanation",
    "generate_diagnostic_assessment",
    "generate_exam_blueprint",
    "generate_explainable_recommendations",
    "generate_learning_path",
    "generate_mock_exam",
    "generate_offline_revision_notes",
    "generate_preparation_plan",
    "generate_revision_schedule",
    "get_ai_config",
    "get_offline_quiz",
    "grade_quiz_attempt",
    "ground_answer_in_lesson",
    "is_ambiguous_question",
    "load_educational_terms",
    "measure_latency",
    "measure_learning_improvement",
    "normalize_confidence",
    "normalize_prompt_type",
    "normalize_student_answer_text",
    "parse_json_strict",
    "parse_practice_questions",
    "parse_question_paper",
    "plan_assessment",
    "plan_prerequisite_aware_revision",
    "predict_concept_retention",
    "predict_learning_gaps",
    "predict_retention_for_profile",
    "rank_learning_priorities",
    "rank_lesson_matches",
    "recommend_revision_topics",
    "recover_structured_json",
    "resolve_language",
    "resolve_offline_hierarchy",
    "rule_based_offline_help",
    "run_evaluation_suite",
    "run_round4_benchmarks",
    "run_round7_benchmarks",
    "search_downloaded_lessons",
    "select_exam_questions",
    "select_revision_strategy",
    "select_teaching_strategy",
    "trim_conversation_history",
    "validate_ai_response_payload",
    "validate_concept_explanation",
    "validate_mcq_list",
    "validate_revision_notes",
    "validate_step_by_step",
    "verify_evidence_grounding",
    "verify_misconception_corrected",
]
