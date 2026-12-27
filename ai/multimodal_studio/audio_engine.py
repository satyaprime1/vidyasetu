"""Provider-independent AI Audio Learning Engine."""

from __future__ import annotations

from typing import Any, Protocol


class TTSProvider(Protocol):
    """Protocol for pluggable text-to-speech providers."""

    def synthesize(self, text: str, *, language: str = "en") -> str | None:
        ...


def build_audio_narration(
    transformed_lesson: dict[str, Any],
    *,
    language: str = "en",
    offline_mode: bool = True,
    tts_provider: TTSProvider | None = None,
) -> dict[str, Any]:
    """Generate segmented narration scripts and optional TTS audio references."""
    if not transformed_lesson.get("ok"):
        return {"ok": False, "audio_generated": False, "error": "Invalid transformed lesson."}

    lang = language.lower()
    notes = transformed_lesson.get("structured_study_notes") or []
    summary = transformed_lesson.get("chapter_summary") or ""
    title = transformed_lesson["lesson_reference"]["title"]

    if lang == "te" and transformed_lesson.get("key_terminology"):
        terms = ", ".join(t["term_te"] for t in transformed_lesson["key_terminology"])
        intro = f"పాఠం: {title}. [pause 1s] ముఖ్య పదాలు: {terms}."
    else:
        intro = f"Lesson: {title}. [pause 1s] {summary}"

    sections: list[dict[str, Any]] = [{"section": 1, "script": intro}]
    for idx, note in enumerate(notes, start=2):
        clean_note = note.lstrip("- ").strip()
        sections.append({"section": idx, "script": f"{clean_note} [pause 1s]"})

    full_script = " ".join(s["script"] for s in sections)

    if offline_mode or tts_provider is None:
        return {
            "ok": True,
            "language": lang,
            "audio_generated": False,
            "audio_reference": None,
            "status": "script_only_tts_unavailable",
            "narration_sections": sections,
            "full_narration_script": full_script,
            "offline_mode": offline_mode,
            "note": (
                "Offline mode active; returning narration script without calling external TTS."
                if offline_mode
                else "No TTS provider configured; returning narration script."
            ),
        }

    audio_ref = tts_provider.synthesize(full_script, language=lang)
    return {
        "ok": True,
        "language": lang,
        "audio_generated": bool(audio_ref),
        "audio_reference": audio_ref,
        "status": "audio_ready" if audio_ref else "script_only_provider_failed",
        "narration_sections": sections,
        "full_narration_script": full_script,
        "offline_mode": False,
    }
