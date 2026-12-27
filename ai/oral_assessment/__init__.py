"""VidyaSetu Round 8 Oral Viva & Teach-Back Intelligence."""

from ai.oral_assessment.oral_viva_engine import conduct_oral_viva_turn
from ai.oral_assessment.speech_input_adapter import SpeechTranscriber, process_speech_input
from ai.oral_assessment.teach_back_analyzer import evaluate_teach_back
from ai.oral_assessment.viva_session import OralVivaSession

__all__ = [
    "OralVivaSession",
    "SpeechTranscriber",
    "conduct_oral_viva_turn",
    "evaluate_teach_back",
    "process_speech_input",
]
