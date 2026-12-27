"""AI Oral Viva Examiner evaluating conceptual understanding."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer
from ai.oral_assessment.speech_input_adapter import SpeechTranscriber, process_speech_input


def conduct_oral_viva_turn(
    *,
    viva_question: str,
    expected_concepts: list[str],
    transcript_text: str | None = None,
    audio_payload: Any = None,
    language: str = "en",
    offline_mode: bool = True,
    transcriber: SpeechTranscriber | None = None,
) -> dict[str, Any]:
    """Evaluate a spoken viva answer and generate a targeted follow-up question."""
    speech = process_speech_input(
        transcript_text=transcript_text,
        audio_payload=audio_payload,
        language=language,
        offline_mode=offline_mode,
        transcriber=transcriber,
    )
    if not speech["transcribed"]:
        return {
            "ok": False,
            "status": speech["status"],
            "speech": speech,
            "evaluation": None,
            "follow_up_question": None,
        }

    eval_res = evaluate_subjective_answer(
        question=viva_question,
        student_answer=speech["text"],
        key_concepts=expected_concepts,
        max_marks=5.0,
    )
    missing = eval_res.get("missing_concepts", [])

    if missing:
        follow_up = (
            f"మీరు '{missing[0]}' గురించి మరింత స్పష్టంగా వివరించగలరా?"
            if language.lower() == "te"
            else f"Can you explain how '{missing[0]}' connects to your answer?"
        )
    else:
        follow_up = (
            "బాగా చెప్పారు! దీనికి ఒక నిజ జీవిత ఉదాహరణ ఇవ్వగలరా?"
            if language.lower() == "te"
            else "Well explained! Can you give one real-world example of this concept?"
        )

    return {
        "ok": True,
        "status": "evaluated",
        "language": language,
        "speech": speech,
        "evaluation": eval_res,
        "missing_concepts": missing,
        "follow_up_question": follow_up,
        "evaluates_concept_not_accent": True,
    }
