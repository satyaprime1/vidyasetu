"""Feature 1B — AI Pedagogical Quality & Scaffolding Auditor."""

from __future__ import annotations

import re
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.curriculum_intelligence.cognitive_load_analyzer import (
    CognitiveLoadRules,
    analyze_cognitive_load,
    get_grade_cognitive_rules,
)

_SCAFFOLDING_MARKERS: tuple[str, ...] = (
    "step 1",
    "step 2",
    "first,",
    "next,",
    "finally,",
    "1.",
    "2.",
    "let us understand",
    "means that",
    "is defined as",
    "in simple words",
)


def _has_scaffolding(text: str) -> bool:
    lower = text.lower()
    hits = sum(1 for m in _SCAFFOLDING_MARKERS if m in lower)
    return hits >= 1


def _detect_step_by_step_quality(text: str) -> str:
    lower = text.lower()
    step_hits = sum(1 for m in ("step 1", "step 2", "step 3", "first", "then", "finally", "1.", "2.", "3.") if m in lower)
    if step_hits >= 3:
        return "strong"
    if step_hits >= 1:
        return "basic"
    return "missing"


def audit_pedagogical_quality(
    *,
    lessons: list[dict[str, Any]],
    grade: str | int | None = "Class 8",
    graph: ConceptGraph | None = None,
    rules: CognitiveLoadRules | None = None,
    known_prerequisites: list[str] | None = None,
) -> dict[str, Any]:
    """Audit educational lessons for cognitive load, prerequisites, scaffolding, examples, and progression."""
    cg = graph or build_class8_curriculum_graph()
    cfg = rules or get_grade_cognitive_rules(grade)

    covered_concepts: set[str] = {c.lower() for c in (known_prerequisites or [])}
    lesson_reports: list[dict[str, Any]] = []
    all_difficulties: list[dict[str, Any]] = []
    all_missing_prereqs: set[str] = set()
    all_recommendations: list[dict[str, Any]] = []
    source_references: list[str] = []

    prev_lesson_concepts: set[str] = set()

    for idx, lesson in enumerate(lessons):
        if not isinstance(lesson, dict):
            continue
        lid = str(lesson.get("id") or f"lesson_{idx + 1}")
        title = str(lesson.get("title") or lid)
        content = str(lesson.get("content") or lesson.get("summary") or "")
        sref = str(lesson.get("source_ref") or f"{lid}:section_1")
        source_references.append(sref)

        lesson_concepts = [str(c) for c in (lesson.get("concepts") or []) if c]
        if not lesson_concepts and content:
            lower_c = content.lower()
            lesson_concepts = [cname for cname in cg.nodes if cname.lower() in lower_c]

        cog = analyze_cognitive_load(
            content,
            concepts=lesson_concepts,
            grade=grade,
            rules=cfg,
            source_ref=sref,
        )

        issues: list[dict[str, Any]] = []
        lesson_missing_prereqs: list[str] = []

        # 1. Prerequisite availability check via ConceptGraph + explicit lesson prerequisites
        explicit_prereqs = [str(p) for p in (lesson.get("prerequisites") or []) if p]
        graph_prereqs: list[str] = []
        for c in lesson_concepts:
            if c in cg.nodes:
                graph_prereqs.extend(cg.get_prerequisites(c))

        for pre in sorted(set(explicit_prereqs + graph_prereqs)):
            pre_low = pre.lower()
            # Check if prerequisite was covered in prior lessons or explicitly defined in current lesson
            defined_here = bool(re.search(rf"\b{re.escape(pre_low)}\b\s+(is|means|refers to|defined as)", content.lower()))
            if pre_low not in covered_concepts and not defined_here:
                lesson_missing_prereqs.append(pre)
                all_missing_prereqs.add(pre)

        if lesson_missing_prereqs:
            issues.append(
                {
                    "issue_type": "missing_prerequisite_explanation",
                    "severity": "high",
                    "description": (
                        f"Lesson '{title}' introduces concepts {lesson_concepts} without foundational "
                        f"explanation of prerequisite(s): {', '.join(lesson_missing_prereqs)}."
                    ),
                    "source_ref": sref,
                }
            )
            all_recommendations.append(
                {
                    "lesson_id": lid,
                    "issue_type": "missing_prerequisite_explanation",
                    "recommendation": f"Add a brief foundational recap of {', '.join(lesson_missing_prereqs)} before '{title}'.",
                    "source_ref": sref,
                    "human_review_required": True,
                }
            )

        # 2 & 6. Excessive technical terminology & excessive information density in short section
        flags = cog.get("cognitive_load_flags", [])
        if "excessive_technical_terminology" in flags:
            issues.append(
                {
                    "issue_type": "excessive_technical_terminology",
                    "severity": "medium",
                    "description": (
                        f"Terminology density ({cog['metrics']['terminology_density_per_100_words']} per 100 words) "
                        f"exceeds Grade {cfg.grade_level} threshold ({cfg.max_terminology_density_per_100_words})."
                    ),
                    "source_ref": sref,
                }
            )
            all_recommendations.append(
                {
                    "lesson_id": lid,
                    "issue_type": "excessive_technical_terminology",
                    "recommendation": "Replace non-essential jargon with plain-language explanations and define key terms inline.",
                    "source_ref": sref,
                    "human_review_required": True,
                }
            )

        if "excessive_concept_density" in flags:
            issues.append(
                {
                    "issue_type": "excessive_information_density",
                    "severity": "medium",
                    "description": (
                        f"Section packs {cog['metrics']['concept_count']} concepts into {cog['metrics']['word_count']} words "
                        f"(density {cog['metrics']['concept_density_per_100_words']} > {cfg.max_concepts_per_100_words})."
                    ),
                    "source_ref": sref,
                }
            )
            all_recommendations.append(
                {
                    "lesson_id": lid,
                    "issue_type": "excessive_information_density",
                    "recommendation": "Split this dense section into smaller sub-sections with one core concept per block.",
                    "source_ref": sref,
                    "human_review_required": True,
                }
            )

        # 3. Example relevance and difficulty check
        examples = lesson.get("examples") or []
        for ex_idx, ex in enumerate(examples):
            ex_text = ex.get("text", "") if isinstance(ex, dict) else str(ex)
            ex_cog = analyze_cognitive_load(ex_text, grade=grade, rules=cfg, source_ref=f"{sref}:example_{ex_idx + 1}")
            ex_tech = set(ex_cog.get("metrics", {}).get("unique_technical_terms", []))
            lesson_tech = set(cog.get("metrics", {}).get("unique_technical_terms", []))
            unexplained_in_example = sorted(ex_tech - lesson_tech)
            if ex_cog.get("complexity_classification") in ("High", "Excessive") or len(unexplained_in_example) >= 2:
                issues.append(
                    {
                        "issue_type": "inappropriate_example_difficulty",
                        "severity": "medium",
                        "description": (
                            f"Example {ex_idx + 1} is more complex than the target explanation or introduces "
                            f"unexplained terms: {', '.join(unexplained_in_example) or 'high sentence/term load'}."
                        ),
                        "source_ref": f"{sref}:example_{ex_idx + 1}",
                    }
                )
                all_recommendations.append(
                    {
                        "lesson_id": lid,
                        "issue_type": "inappropriate_example_difficulty",
                        "recommendation": "Replace with an everyday example (e.g., torch battery, bulb, switch) matching the concept level.",
                        "source_ref": f"{sref}:example_{ex_idx + 1}",
                        "human_review_required": True,
                    }
                )

        # 4. Scaffolding and step-by-step explanation quality
        step_quality = _detect_step_by_step_quality(content)
        has_abstract = bool(cog.get("metrics", {}).get("abstract_concepts_detected"))
        if (has_abstract or cog.get("complexity_classification") in ("High", "Excessive")) and not _has_scaffolding(content):
            issues.append(
                {
                    "issue_type": "missing_scaffolding",
                    "severity": "high",
                    "description": f"Lesson '{title}' introduces abstract or complex ideas without step-by-step scaffolding or concrete analogies.",
                    "source_ref": sref,
                }
            )
            all_recommendations.append(
                {
                    "lesson_id": lid,
                    "issue_type": "missing_scaffolding",
                    "recommendation": "Add numbered step-by-step explanation and a concrete everyday analogy before formal definitions.",
                    "source_ref": sref,
                    "human_review_required": True,
                }
            )

        # 5. Abrupt jump between learning stages
        if idx > 0 and prev_lesson_concepts and lesson_concepts:
            connected = False
            for lc in lesson_concepts:
                if lc in cg.nodes:
                    prereqs_low = {p.lower() for p in cg.get_prerequisites(lc)}
                    if prereqs_low & prev_lesson_concepts or lc.lower() in prev_lesson_concepts:
                        connected = True
                        break
            if not connected and lesson_missing_prereqs:
                issues.append(
                    {
                        "issue_type": "abrupt_stage_jump",
                        "severity": "medium",
                        "description": f"Abrupt progression jump into '{title}' without bridging from previous lesson concepts.",
                        "source_ref": sref,
                    }
                )

        # Update covered concepts after evaluating this lesson
        for c in lesson_concepts:
            covered_concepts.add(c.lower())
        prev_lesson_concepts = {c.lower() for c in lesson_concepts}

        # Section-level granularity check if explicit sections are supplied
        prev_sec_concepts: set[str] = set()
        for sec_idx, sec in enumerate(lesson.get("sections") or []):
            if not isinstance(sec, dict):
                continue
            sec_id = str(sec.get("section_id") or f"{lid}:sec_{sec_idx + 1}")
            sec_text = str(sec.get("content") or "")
            sec_concepts = [str(c) for c in (sec.get("concepts") or []) if c]
            sec_cog = analyze_cognitive_load(sec_text, concepts=sec_concepts, grade=grade, rules=cfg, source_ref=f"{sref}:{sec_id}")
            if "excessive_concept_density" in sec_cog.get("cognitive_load_flags", []):
                issues.append(
                    {
                        "issue_type": "excessive_information_density",
                        "severity": "medium",
                        "description": f"Section '{sec_id}' packs excessive concepts in {sec_cog['metrics']['word_count']} words.",
                        "source_ref": f"{sref}:{sec_id}",
                    }
                )
            if sec_idx > 0 and prev_sec_concepts and sec_concepts:
                sec_connected = any(
                    (c in cg.nodes and ({p.lower() for p in cg.get_prerequisites(c)} & prev_sec_concepts))
                    or c.lower() in prev_sec_concepts
                    for c in sec_concepts
                )
                if not sec_connected:
                    issues.append(
                        {
                            "issue_type": "abrupt_stage_jump",
                            "severity": "medium",
                            "description": f"Abrupt conceptual jump into section '{sec_id}' without bridging from previous section.",
                            "source_ref": f"{sref}:{sec_id}",
                        }
                    )
            prev_sec_concepts = {c.lower() for c in sec_concepts}

        all_difficulties.extend(issues)
        lesson_status = "APPROPRIATE" if not issues else ("HIGH_COGNITIVE_LOAD" if any(i["severity"] == "high" for i in issues) else "NEEDS_SCAFFOLDING")

        lesson_reports.append(
            {
                "lesson_id": lid,
                "title": title,
                "source_ref": sref,
                "pedagogical_status": lesson_status,
                "explanation_complexity_classification": cog.get("complexity_classification"),
                "step_by_step_quality": step_quality,
                "cognitive_load": cog,
                "missing_prerequisite_concepts": lesson_missing_prereqs,
                "identified_difficulties": issues,
            }
        )

    return {
        "ok": True,
        "grade": f"Grade {cfg.grade_level}",
        "assesses_material_only": True,
        "measures_student_ability": False,
        "pedagogical_quality_report": {
            "total_lessons_audited": len(lesson_reports),
            "appropriate_count": sum(1 for r in lesson_reports if r["pedagogical_status"] == "APPROPRIATE"),
            "needs_scaffolding_count": sum(1 for r in lesson_reports if r["pedagogical_status"] == "NEEDS_SCAFFOLDING"),
            "high_cognitive_load_count": sum(1 for r in lesson_reports if r["pedagogical_status"] == "HIGH_COGNITIVE_LOAD"),
            "lesson_reports": lesson_reports,
        },
        "identified_cognitive_difficulties": all_difficulties,
        "missing_prerequisite_concepts": sorted(all_missing_prereqs),
        "recommended_improvements": all_recommendations,
        "supporting_source_references": sorted(set(source_references)),
    }
