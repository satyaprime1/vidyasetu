"""VidyaSetu Round 9 AI Socratic Debate & Critical Thinking Engine."""

from ai.critical_thinking.argument_analyzer import evaluate_student_argument
from ai.critical_thinking.debate_generator import generate_discussion_prompt
from ai.critical_thinking.debate_session import SocraticDebateSession

__all__ = [
    "SocraticDebateSession",
    "evaluate_student_argument",
    "generate_discussion_prompt",
]
