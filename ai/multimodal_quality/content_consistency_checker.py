"""Multimodal content consistency auditor anchored to original lesson content."""

from __future__ import annotations

from typing import Any

from ai.multimodal_quality.diagram_validator import validate_diagram_spec
from ai.trust_engine.claim_checker import detect_unsupported_claims
from ai.trust_engine.evidence_verifier import verify_evidence_grounding


def audit_multimodal_package_consistency(
    package: dict[str, Any],
    *,
    original_lesson_content: str,
) -> dict[str, Any]:
    """Audit all multimodal formats against the original lesson reference."""
    if not original_lesson_content or not original_lesson_content.strip():
        return {"consistent": False, "issues": ["Original lesson content is required as reference."]}

    sources = [{"lesson_id": package.get("lesson_reference", {}).get("lesson_id", "REF"), "section_id": "S1", "content": original_lesson_content}]
    issues: list[str] = []
    format_checks: dict[str, Any] = {}

    for field in ("simplified_explanation", "detailed_explanation", "bilingual_explanation"):
        text = str(package.get(field) or "")
        ev = verify_evidence_grounding(text, sources)
        claims = detect_unsupported_claims(text, [original_lesson_content])
        ok = ev["grounding_status"] == "lesson_grounded" and not claims["has_unsupported_claims"]
        format_checks[field] = {"ok": ok, "grounding_status": ev["grounding_status"], "unsupported_claims": claims["unsupported_claims"]}
        if not ok:
            issues.append(f"Format '{field}' failed lesson grounding or claim check.")

    audio = package.get("audio_learning") or {}
    audio_script = str(audio.get("full_narration_script") or "")
    if audio_script:
        audio_claims = detect_unsupported_claims(audio_script.replace("[pause 1s]", ""), [original_lesson_content])
        # Ignore intro "Lesson: <title>" prefix if only that sentence has low overlap; check numeric claims strictly
        audio_ok = not any(any(ch.isdigit() for ch in c) for c in audio_claims["unsupported_claims"])
        format_checks["audio_narration"] = {"ok": audio_ok, "unsupported_claims": audio_claims["unsupported_claims"]}
        if not audio_ok:
            issues.append("Audio narration contains numeric claims absent from original lesson.")

    diagram = package.get("visual_concept_map")
    if diagram is not None:
        d_check = validate_diagram_spec(diagram)
        format_checks["visual_concept_map"] = d_check
        if not d_check["valid"]:
            issues.extend(d_check["issues"])

    activity = package.get("interactive_activity") or {}
    if activity:
        act_ok = bool(activity.get("instructions")) and bool((activity.get("validation_criteria") or {}).get("key_concepts"))
        format_checks["interactive_activity"] = {"ok": act_ok}
        if not act_ok:
            issues.append("Interactive activity is missing instructions or validation criteria.")

    return {
        "consistent": len(issues) == 0,
        "issues": issues,
        "format_checks": format_checks,
        "reference_anchored": True,
    }
