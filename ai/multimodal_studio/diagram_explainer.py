"""Visual Question & Diagram Explanation with honest image-processing boundaries."""

from __future__ import annotations

from typing import Any


def explain_educational_diagram(
    *,
    diagram_title: str,
    elements: list[str] | None = None,
    connections: list[str] | None = None,
    lesson_content: str = "",
    image_provided: bool = False,
    image_unclear: bool = False,
    offline_mode: bool = True,
) -> dict[str, Any]:
    """Explain structured diagram elements or report vision-provider/clarity boundaries."""
    if image_unclear:
        return {
            "ok": False,
            "status": "unclear_image_retry_requested",
            "explanation": "The supplied diagram image is unclear. Please upload a sharper, well-lit image.",
            "gemini_called": False,
        }

    if image_provided and not elements:
        return {
            "ok": False,
            "status": "vision_provider_unavailable" if offline_mode else "vision_extraction_required",
            "explanation": (
                "Cannot interpret a raw diagram image offline without extracted element labels. "
                "Supply structured diagram elements or connect an online vision provider."
            ),
            "gemini_called": False,
        }

    elems = [e.strip() for e in (elements or []) if e and e.strip()]
    conns = [c.strip() for c in (connections or []) if c and c.strip()]
    if not elems:
        return {
            "ok": False,
            "status": "missing_diagram_elements",
            "explanation": "No visible diagram elements were provided.",
            "gemini_called": False,
        }

    steps = [f"1. Visible elements in '{diagram_title}': {', '.join(elems)}."]
    if conns:
        steps.append(f"2. Relationships: {'; '.join(conns)}.")
    if lesson_content.strip():
        steps.append(f"3. Lesson connection: {lesson_content.strip()[:220]}")

    return {
        "ok": True,
        "status": "explained",
        "diagram_title": diagram_title,
        "visible_elements": elems,
        "relationships": conns,
        "step_by_step_explanation": steps,
        "gemini_called": False,
        "source": "local_diagram_explainer",
    }
