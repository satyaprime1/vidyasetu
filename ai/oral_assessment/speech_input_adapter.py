"""Provider-independent speech input adapter without storing raw audio."""

from __future__ import annotations

from typing import Any, Protocol


class SpeechTranscriber(Protocol):
    """Protocol for pluggable speech-to-text providers."""

    def transcribe(self, audio_payload: Any, *, language: str = "en") -> str | None:
        ...


def process_speech_input(
    *,
    transcript_text: str | None = None,
    audio_payload: Any = None,
    language: str = "en",
    offline_mode: bool = True,
    transcriber: SpeechTranscriber | None = None,
) -> dict[str, Any]:
    """Obtain verified transcription without storing raw audio or faking STT."""
    if transcript_text and transcript_text.strip():
        return {
            "transcribed": True,
            "status": "transcript_provided",
            "text": transcript_text.strip(),
            "language": language,
            "raw_audio_retained": False,
        }

    if audio_payload is None:
        return {
            "transcribed": False,
            "status": "no_speech_input",
            "text": None,
            "language": language,
            "raw_audio_retained": False,
        }

    if offline_mode or transcriber is None:
        return {
            "transcribed": False,
            "status": "speech_provider_unavailable",
            "text": None,
            "language": language,
            "raw_audio_retained": False,
            "note": "Speech transcription requires an online/configured STT provider.",
        }

    text = transcriber.transcribe(audio_payload, language=language)
    if not text or not text.strip():
        return {
            "transcribed": False,
            "status": "transcription_failed",
            "text": None,
            "language": language,
            "raw_audio_retained": False,
        }

    return {
        "transcribed": True,
        "status": "transcribed",
        "text": text.strip(),
        "language": language,
        "raw_audio_retained": False,
    }
