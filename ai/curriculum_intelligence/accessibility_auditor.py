"""Feature 3A — AI Curriculum Language & Learning Material Accessibility Auditor."""

from __future__ import annotations

import re
from typing import Any

from ai.curriculum_intelligence.cognitive_load_analyzer import analyze_cognitive_load
from ai.quality_engine.multilingual_quality import CURATED_TELUGU_SCIENCE_TERMS, evaluate_telugu_english_quality


def _has_structured_formatting(text: str) -> bool:
    return bool(re.search(r"(^|\n)\s*(#|\*|-|\d+\.|step\s+\d+)", text, re.I))


def audit_curriculum_accessibility(
    *,
    lessons: list[dict[str, Any]] | None = None,
    multimodal_packages: list[dict[str, Any]] | None = None,
    grade: str | int | None = "Class 8",
) -> dict[str, Any]:
    """Audit language and learning-material accessibility without diagnosing disabilities."""
    issues: list[dict[str, Any]] = []
    recommendations: list[dict[str, Any]] = []
    source_references: list[str] = []

    def _add(
        *,
        resource_id: str,
        category: str,
        issue_type: str,
        description: str,
        recommendation: str,
        source_ref: str,
    ) -> None:
        issues.append(
            {
                "resource_id": resource_id,
                "category": category,
                "issue_type": issue_type,
                "description": description,
                "source_ref": source_ref,
            }
        )
        recommendations.append(
            {
                "resource_id": resource_id,
                "issue_type": issue_type,
                "recommendation": recommendation,
                "source_ref": source_ref,
                "human_review_required": True,
            }
        )

    for idx, lesson in enumerate(lessons or []):
        if not isinstance(lesson, dict):
            continue
        lid = str(lesson.get("id") or f"lesson_{idx + 1}")
        sref = str(lesson.get("source_ref") or f"{lid}:content")
        source_references.append(sref)
        content = str(lesson.get("content") or lesson.get("summary") or "")

        # 1. Language accessibility: complex wording & technical terminology
        cog = analyze_cognitive_load(content, concepts=lesson.get("concepts"), grade=grade, source_ref=sref)
        if cog.get("ok"):
            flags = cog.get("cognitive_load_flags", [])
            if "high_sentence_complexity" in flags or "excessive_technical_terminology" in flags:
                _add(
                    resource_id=lid,
                    category="language_accessibility",
                    issue_type="complex_wording_or_terminology",
                    description=f"High sentence/terminology load ({cog['complexity_classification']}) makes text harder to parse.",
                    recommendation="Provide a plain-language summary with shorter sentences and inline glossary definitions.",
                    source_ref=sref,
                )
            if "overly_long_section" in flags:
                _add(
                    resource_id=lid,
                    category="learning_material_accessibility",
                    issue_type="overly_long_section",
                    description=f"Section length ({cog['metrics']['word_count']} words) exceeds recommended reading chunk.",
                    recommendation="Break the section into shorter, numbered sub-sections with key takeaways.",
                    source_ref=sref,
                )

        # Incomplete definitions check
        for concept in lesson.get("concepts") or []:
            c_low = str(concept).lower()
            if c_low and c_low in content.lower():
                has_def = bool(re.search(rf"\b{re.escape(c_low)}\b\s+(is|are|means|refers to|defined as)", content.lower()))
                if not has_def and len(content.split()) < 40:
                    _add(
                        resource_id=lid,
                        category="language_accessibility",
                        issue_type="incomplete_definition",
                        description=f"Concept '{concept}' is mentioned without a clear definition.",
                        recommendation=f"Add a clear, one-sentence definition of '{concept}' in English and Telugu.",
                        source_ref=sref,
                    )

        # Missing Telugu explanation
        te_text = str(lesson.get("telugu_explanation") or "").strip()
        if not te_text:
            _add(
                resource_id=lid,
                category="language_accessibility",
                issue_type="missing_telugu_explanation",
                description=f"Lesson '{lid}' has no Telugu explanation.",
                recommendation="Add a Telugu explanation using curated scientific terminology for bilingual learners.",
                source_ref=sref,
            )
        else:
            expected_te = [
                CURATED_TELUGU_SCIENCE_TERMS[c.lower()]
                for c in (lesson.get("concepts") or [])
                if str(c).lower() in CURATED_TELUGU_SCIENCE_TERMS
            ]
            te_eval = evaluate_telugu_english_quality(te_text, expected_language="te", expected_terms=expected_te or None)
            if not te_eval["passed"]:
                _add(
                    resource_id=lid,
                    category="language_accessibility",
                    issue_type="inconsistent_bilingual_terminology",
                    description=f"Telugu explanation has terminology/quality issues: {te_eval['issues']}",
                    recommendation="Align Telugu scientific terms with the curated VidyaSetu glossary.",
                    source_ref=sref,
                )

        # 2. Learning material accessibility: diagram descriptions, structure, step-by-step, alternatives
        has_diagram = bool(lesson.get("has_diagram") or lesson.get("diagram") or lesson.get("visual_concept_map"))
        diag_desc = str(lesson.get("diagram_description") or lesson.get("alt_text") or "").strip()
        if has_diagram and not diag_desc:
            _add(
                resource_id=lid,
                category="learning_material_accessibility",
                issue_type="missing_diagram_description",
                description=f"Lesson '{lid}' includes a diagram without a textual description/alt-text.",
                recommendation="Add a structured text-based diagram description explaining each component and connection.",
                source_ref=sref,
            )

        if len(content.split()) >= 50 and not _has_structured_formatting(content):
            _add(
                resource_id=lid,
                category="learning_material_accessibility",
                issue_type="missing_structured_explanation",
                description=f"Lesson '{lid}' is an unstructured text block without headings, bullets, or numbered steps.",
                recommendation="Format the explanation using clear headings, bullet points, and numbered steps.",
                source_ref=sref,
            )

        if not (lesson.get("simplified_notes") or lesson.get("audio_script") or te_text):
            _add(
                resource_id=lid,
                category="learning_material_accessibility",
                issue_type="insufficient_alternative_explanations",
                description=f"Lesson '{lid}' lacks alternative formats (simplified notes, Telugu, or audio script).",
                recommendation="Provide simplified notes and an offline audio narration script alongside the main text.",
                source_ref=sref,
            )

    # Also check multimodal packages if supplied
    for idx, pkg in enumerate(multimodal_packages or []):
        if not isinstance(pkg, dict):
            continue
        pid = str(pkg.get("package_id") or pkg.get("outcome_id") or f"pkg_{idx + 1}")
        sref = str(pkg.get("source_ref") or f"{pid}:multimodal")
        source_references.append(sref)
        if (pkg.get("visual_concept_map") or pkg.get("diagram")) and not str(pkg.get("diagram_description") or "").strip():
            _add(
                resource_id=pid,
                category="learning_material_accessibility",
                issue_type="missing_diagram_description",
                description=f"Multimodal package '{pid}' has a visual diagram without text description.",
                recommendation="Add a text-based diagram description for screen-reader and text-only offline access.",
                source_ref=sref,
            )
        if not str(pkg.get("telugu_explanation") or "").strip():
            _add(
                resource_id=pid,
                category="language_accessibility",
                issue_type="missing_telugu_explanation",
                description=f"Multimodal package '{pid}' is missing a Telugu explanation.",
                recommendation="Add a Telugu explanation aligned with curated terminology.",
                source_ref=sref,
            )

    return {
        "ok": True,
        "diagnoses_disabilities": False,
        "assumes_personal_abilities": False,
        "accessible": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "recommendations": recommendations,
        "supporting_source_references": sorted(set(source_references)),
    }
