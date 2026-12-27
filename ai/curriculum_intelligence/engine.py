"""Unified Round 11 AI Curriculum Intelligence & Learning Outcome Alignment Engine."""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.curriculum_intelligence.accessibility_auditor import audit_curriculum_accessibility
from ai.curriculum_intelligence.assessment_alignment import analyze_assessment_alignment
from ai.curriculum_intelligence.concept_consistency_detector import detect_concept_consistency
from ai.curriculum_intelligence.concept_drift_analyzer import analyze_concept_drift
from ai.curriculum_intelligence.content_consistency_auditor import audit_multimodal_curriculum_consistency
from ai.curriculum_intelligence.coverage_analyzer import CoverageRules, analyze_curriculum_coverage_gaps
from ai.curriculum_intelligence.curriculum_diff_analyzer import analyze_curriculum_version_diff
from ai.curriculum_intelligence.curriculum_parser import parse_curriculum_document
from ai.curriculum_intelligence.improvement_recommender import generate_content_improvements
from ai.curriculum_intelligence.multilingual_alignment import verify_bilingual_outcome_alignment
from ai.curriculum_intelligence.outcome_mapper import map_outcomes_to_resources
from ai.curriculum_intelligence.outcome_transfer_analyzer import analyze_outcome_transfer_coverage
from ai.curriculum_intelligence.pedagogical_quality_auditor import audit_pedagogical_quality
from ai.curriculum_intelligence.pedagogical_recommendation_engine import build_pedagogical_recommendations
from ai.curriculum_intelligence.resource_equity_analyzer import analyze_resource_equity


class CurriculumIntelligenceEngine:
    """Offline-first, version-aware orchestrator for Round 11 Curriculum Intelligence."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        # Cache keyed by (version, version_hash, resource_hash) to prevent stale results
        self._analysis_cache: dict[tuple[str, str, str], dict[str, Any]] = {}

    def analyze(
        self,
        *,
        curriculum_source: str | dict[str, Any],
        source_name: str = "supplied_curriculum",
        version: str = "v1",
        is_official: bool = False,
        lessons: list[dict[str, Any]] | None = None,
        activities: list[dict[str, Any]] | None = None,
        questions: list[dict[str, Any]] | None = None,
        projects: list[dict[str, Any]] | None = None,
        multimodal_packages: list[dict[str, Any]] | None = None,
        bilingual_pairs: list[dict[str, Any]] | None = None,
        coverage_rules: CoverageRules | None = None,
        cross_resources: list[dict[str, Any]] | None = None,
        previous_resources: list[dict[str, Any]] | None = None,
        available_resources: list[str] | None = None,
        unavailable_resources: list[str] | None = None,
        max_budget: float | None = None,
        verified_pricing: dict[str, float] | None = None,
        grade: str | int | None = None,
        offline_mode: bool = True,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Run the full curriculum intelligence pipeline offline-first."""
        t0 = time.perf_counter()
        parsed = parse_curriculum_document(
            curriculum_source,
            source_name=source_name,
            version=version,
            is_official=is_official,
        )
        if not parsed.get("ok"):
            return {
                "ok": False,
                "offline_mode": offline_mode,
                "gemini_called": False,
                "analysis_origin": "local_deterministic_curriculum_engine",
                "parsed_curriculum": parsed,
                "error": parsed.get("error"),
            }

        res_sig = hashlib.sha256(
            json.dumps(
                {
                    "lessons": lessons,
                    "activities": activities,
                    "questions": questions,
                    "projects": projects,
                    "multimodal_packages": multimodal_packages,
                    "bilingual_pairs": bilingual_pairs,
                    "cross_resources": cross_resources,
                    "previous_resources": previous_resources,
                    "available_resources": available_resources,
                    "unavailable_resources": unavailable_resources,
                    "max_budget": max_budget,
                    "grade": grade,
                    "offline_mode": offline_mode,
                },
                sort_keys=True,
                default=str,
            ).encode("utf-8")
        ).hexdigest()[:16]
        cache_key = (version, parsed["version_hash"], res_sig)
        if use_cache and cache_key in self._analysis_cache:
            cached = dict(self._analysis_cache[cache_key])
            cached["cache_hit"] = True
            return cached

        outcomes = parsed["learning_outcomes"]
        mapping_result = map_outcomes_to_resources(
            learning_outcomes=outcomes,
            lessons=lessons,
            activities=activities,
            questions=questions,
            projects=projects,
            graph=self.graph,
        )

        coverage = analyze_curriculum_coverage_gaps(
            learning_outcomes=outcomes,
            outcome_mappings=mapping_result["mappings"],
            graph=self.graph,
            rules=coverage_rules,
        )

        assessment_align = analyze_assessment_alignment(
            learning_outcomes=outcomes,
            outcome_mappings=mapping_result["mappings"],
            questions=questions,
        )

        out_by_id = {str(o["outcome_id"]): o for o in outcomes}
        consistency_audits: list[dict[str, Any]] = []
        for pkg in multimodal_packages or []:
            if not isinstance(pkg, dict):
                continue
            oid = str(pkg.get("outcome_id") or "")
            ref_out = out_by_id.get(oid)
            if ref_out:
                consistency_audits.append(
                    audit_multimodal_curriculum_consistency(
                        reference_outcome=ref_out,
                        lesson_package=pkg,
                    )
                )

        multilingual_checks: list[dict[str, Any]] = []
        for bp in bilingual_pairs or []:
            if not isinstance(bp, dict):
                continue
            multilingual_checks.append(
                verify_bilingual_outcome_alignment(
                    outcome_id=str(bp.get("outcome_id") or ""),
                    english_text=str(bp.get("english_text") or ""),
                    telugu_text=str(bp.get("telugu_text") or ""),
                    key_english_terms=bp.get("key_english_terms"),
                )
            )

        improvements = generate_content_improvements(
            coverage_report=coverage,
            assessment_alignment=assessment_align,
            consistency_audits=consistency_audits,
            multilingual_checks=multilingual_checks,
        )

        # Advanced Round 11 Capabilities (Pedagogical Quality, Consistency/Drift, Accessibility/Equity, Transfer)
        effective_grade = grade or parsed.get("grade") or "Class 8"
        pedagogical_audit = (
            audit_pedagogical_quality(lessons=lessons, grade=effective_grade, graph=self.graph)
            if lessons
            else None
        )
        cross_resource_consistency = (
            detect_concept_consistency(resources=cross_resources)
            if cross_resources
            else None
        )
        concept_drift = (
            analyze_concept_drift(
                previous_resources=previous_resources,
                current_resources=cross_resources or [],
            )
            if previous_resources
            else None
        )
        accessibility_audit = (
            audit_curriculum_accessibility(
                lessons=lessons,
                multimodal_packages=multimodal_packages,
                grade=effective_grade,
            )
            if (lessons or multimodal_packages)
            else None
        )
        resource_equity = (
            analyze_resource_equity(
                activities=activities,
                projects=projects,
                available_resources=available_resources,
                unavailable_resources=unavailable_resources,
                max_budget=max_budget,
                verified_pricing=verified_pricing,
                offline_only=offline_mode,
            )
            if (activities or projects)
            else None
        )
        transfer_coverage = analyze_outcome_transfer_coverage(
            learning_outcomes=outcomes,
            outcome_mappings=mapping_result["mappings"],
            lessons=lessons,
            activities=activities,
            questions=questions,
            projects=projects,
            graph=self.graph,
        )
        pedagogical_recommendations = build_pedagogical_recommendations(
            pedagogical_audit=pedagogical_audit,
            consistency_report=cross_resource_consistency,
            drift_report=concept_drift,
            accessibility_audit=accessibility_audit,
            resource_equity=resource_equity,
            transfer_coverage=transfer_coverage,
        )

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        result = {
            "ok": True,
            "offline_mode": offline_mode,
            "gemini_called": False,
            "analysis_origin": "local_deterministic_curriculum_engine",
            "cache_hit": False,
            "latency_ms": latency_ms,
            "parsed_curriculum": parsed,
            "outcome_mappings": mapping_result,
            "coverage_report": coverage,
            "assessment_alignment": assessment_align,
            "consistency_audits": consistency_audits,
            "multilingual_checks": multilingual_checks,
            "improvement_recommendations": improvements,
            "pedagogical_quality_audit": pedagogical_audit,
            "cross_resource_consistency": cross_resource_consistency,
            "concept_drift": concept_drift,
            "accessibility_audit": accessibility_audit,
            "resource_equity": resource_equity,
            "outcome_transfer_coverage": transfer_coverage,
            "pedagogical_recommendations": pedagogical_recommendations,
        }
        if use_cache:
            self._analysis_cache[cache_key] = result
        return result

    def compare_versions(
        self,
        *,
        old_parsed: dict[str, Any],
        new_parsed: dict[str, Any],
        existing_mappings: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return analyze_curriculum_version_diff(
            old_curriculum=old_parsed,
            new_curriculum=new_parsed,
            existing_mappings=existing_mappings,
        )
