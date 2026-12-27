"""Central orchestrator for the VidyaSetu Adaptive Multimodal Learning Studio."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.multimodal_quality.content_consistency_checker import (
    audit_multimodal_package_consistency,
)
from ai.multimodal_studio.audio_engine import TTSProvider, build_audio_narration
from ai.multimodal_studio.format_selector import select_learning_formats
from ai.multimodal_studio.lesson_transformer import transform_lesson
from ai.multimodal_studio.micro_learning import generate_micro_activity
from ai.multimodal_studio.visual_engine import generate_visual_diagram_spec
from ai.quality_engine.multilingual_quality import evaluate_telugu_english_quality
from ai.trust_engine.pipeline import TrustValidationPipeline


class AdaptiveMultimodalStudio:
    """Orchestrates validated multimodal learning packages offline-first."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.trust_pipeline = TrustValidationPipeline()

    def build_learning_package(
        self,
        *,
        lesson_id: str,
        title: str,
        content: str,
        root_concept: str,
        section_id: str | None = None,
        page_ref: str | None = None,
        language: str = "en",
        preferred_format: str | None = None,
        topic_mastery_percent: float | None = None,
        offline_mode: bool = True,
        tts_provider: TTSProvider | None = None,
    ) -> dict[str, Any]:
        """Build, validate, and return a multimodal learning package."""
        transformed = transform_lesson(
            lesson_id=lesson_id,
            title=title,
            content=content,
            section_id=section_id,
            page_ref=page_ref,
            language=language,
        )
        if not transformed.get("ok"):
            return {
                "ok": False,
                "package_validated": False,
                "error": transformed.get("error"),
            }

        formats = select_learning_formats(
            preferred_format=preferred_format,
            language=language,
            topic_mastery_percent=topic_mastery_percent,
        )
        audio = build_audio_narration(
            transformed,
            language=language,
            offline_mode=offline_mode,
            tts_provider=tts_provider,
        )
        visual = generate_visual_diagram_spec(
            root_concept=root_concept,
            lesson_id=lesson_id,
            graph=self.graph,
        )
        activity = generate_micro_activity(
            concept=root_concept,
            transformed_lesson=transformed,
        )

        unavailable: list[str] = []
        if not audio.get("audio_generated"):
            unavailable.append("synthesized_audio_file")
        if not visual.get("ok"):
            unavailable.append("visual_concept_map")

        # Grounding & trust validation against original lesson content
        validation = self.trust_pipeline.validate(
            student_input=f"Explain {title}",
            response_type="explanation",
            generated_payload={"response": transformed["chapter_summary"]},
            lesson_sources=[{"lesson_id": lesson_id, "section_id": section_id or "S1", "content": content}],
            cited_references=[{"lesson_id": lesson_id, "section_id": section_id or "S1"}],
        )

        lang_quality = None
        if language.lower() in ("te", "bilingual"):
            lang_quality = evaluate_telugu_english_quality(
                transformed["bilingual_explanation"],
                expected_language="bilingual" if transformed.get("key_terminology") else "en",
            )

        package = {
            "ok": True,
            "offline_mode": offline_mode,
            "gemini_called": False,
            "package_validated": bool(validation["approved"]),
            "lesson_reference": transformed["lesson_reference"],
            "recommended_formats": formats,
            "simplified_explanation": transformed["simplified_explanation"],
            "detailed_explanation": transformed["detailed_explanation"],
            "bilingual_explanation": transformed["bilingual_explanation"],
            "structured_study_notes": transformed["structured_study_notes"],
            "step_by_step_guide": transformed["step_by_step_guide"],
            "key_terminology": transformed["key_terminology"],
            "real_world_examples": transformed["real_world_examples"],
            "audio_learning": audio,
            "visual_concept_map": visual if visual.get("ok") else None,
            "interactive_activity": activity,
            "accessibility": transformed["accessibility"],
            "unavailable_components": unavailable,
            "validation": validation,
            "language_quality": lang_quality,
            "source": "local_multimodal_studio",
        }
        package["consistency_audit"] = audit_multimodal_package_consistency(
            package,
            original_lesson_content=content,
        )
        return package

    @staticmethod
    def validate_cached_package(package: dict[str, Any]) -> dict[str, Any]:
        """Validate a cached multimodal package before offline reuse."""
        if not isinstance(package, dict) or not package.get("ok"):
            return {"valid": False, "reason": "Package is missing or marked invalid."}
        required_keys = ("lesson_reference", "simplified_explanation", "structured_study_notes")
        missing = [k for k in required_keys if not package.get(k)]
        if missing:
            return {"valid": False, "reason": f"Incomplete cached package; missing: {', '.join(missing)}."}
        if not package.get("package_validated"):
            return {"valid": False, "reason": "Cached package was not trust-validated."}
        return {"valid": True, "offline_ready": True, "unavailable_components": package.get("unavailable_components", [])}

    def build_subject_offline_pack(
        self,
        lessons: list[dict[str, Any]],
        *,
        language: str = "en",
        topic_mastery_percent: float | None = None,
    ) -> dict[str, Any]:
        """Build and validate an offline-ready multimodal pack for multiple lessons."""
        packages: list[dict[str, Any]] = []
        failed_lessons: list[dict[str, Any]] = []
        for item in lessons:
            pkg = self.build_learning_package(
                lesson_id=str(item.get("lesson_id") or ""),
                title=str(item.get("title") or ""),
                content=str(item.get("content") or ""),
                root_concept=str(item.get("root_concept") or item.get("title") or ""),
                section_id=item.get("section_id"),
                page_ref=item.get("page_ref"),
                language=language,
                topic_mastery_percent=topic_mastery_percent,
                offline_mode=True,
            )
            if pkg.get("ok") and pkg.get("package_validated"):
                packages.append(pkg)
            else:
                failed_lessons.append({
                    "lesson_id": item.get("lesson_id"),
                    "error": pkg.get("error") or "Validation failed",
                })

        return {
            "offline_mode": True,
            "gemini_called": False,
            "validated_count": len(packages),
            "failed_count": len(failed_lessons),
            "packages": packages,
            "failed_lessons": failed_lessons,
        }
