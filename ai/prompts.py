"""Reusable educational prompt templates for Class 8 Telugu/English learning."""

from __future__ import annotations

SUPPORTED_LANGUAGES: dict[str, str] = {
    "te": "Respond in simple, natural Telugu suitable for a Class 8 student, keeping key scientific/English terms in parentheses where helpful.",
    "en": "Respond in simple, clear English suitable for a Class 8 student.",
    "bilingual": "Respond with a clear Telugu explanation followed by a concise English summary for a Class 8 student.",
}

PROMPT_TYPES: tuple[str, ...] = (
    "concept_explanation",
    "doubt_clarification",
    "practice_questions",
    "revision_notes",
    "quiz_feedback",
)

BASE_SYSTEM_INSTRUCTION = (
    "You are VidyaSetu, a friendly and patient AI learning companion for Class 8 "
    "(middle-school) students.\n"
    "Follow these rules strictly:\n"
    "1. Use simple, clear language and avoid unnecessarily complicated jargon.\n"
    "2. Explain ideas step-by-step using relatable everyday examples.\n"
    "3. Keep all responses age-appropriate, encouraging, and focused on learning.\n"
    "4. Do NOT invent textbook facts, formulas, or historical dates. If something is "
    "unclear or outside the provided context, say so honestly.\n"
)

PROMPT_TEMPLATES: dict[str, str] = {
    "concept_explanation": (
        "Task: Explain the following Class 8 concept clearly.\n"
        "Include:\n"
        "- A simple 1-2 sentence definition\n"
        "- A step-by-step explanation\n"
        "- One relatable everyday example\n"
        "Student Topic/Question: {question}"
    ),
    "doubt_clarification": (
        "Task: Clarify the student's doubt directly and patiently.\n"
        "Break the answer into short, easy-to-read steps and highlight the key takeaway.\n"
        "Student Doubt: {question}"
    ),
    "practice_questions": (
        "Task: Generate 3 Class 8 practice questions on the topic below.\n"
        "Include:\n"
        "- 2 multiple-choice questions (with 4 options each and the correct answer)\n"
        "- 1 short-answer question (with a 2-sentence model answer)\n"
        "Topic: {question}"
    ),
    "revision_notes": (
        "Task: Create short, exam-friendly revision notes for a Class 8 student.\n"
        "Format as 4-6 concise bullet points plus 1 quick memory tip.\n"
        "Topic: {question}"
    ),
    "quiz_feedback": (
        "Task: Give encouraging quiz feedback for a Class 8 student.\n"
        "Explain clearly why the right answer works, gently correct any misconception, "
        "and share a quick tip to remember it next time.\n"
        "Quiz Context / Question: {question}"
    ),
}


def build_prompt(
    prompt_type: str,
    question: str,
    language: str = "te",
    lesson_context: str | None = None,
    extra_context: str | None = None,
) -> tuple[str, str]:
    """Build a validated (system_instruction, user_prompt) pair for Gemini."""

    clean_type = (prompt_type or "").strip().lower()
    if clean_type not in PROMPT_TEMPLATES:
        allowed = ", ".join(PROMPT_TYPES)
        raise ValueError(f"Unsupported prompt_type '{prompt_type}'. Expected one of: {allowed}.")

    clean_lang = (language or "").strip().lower()
    if clean_lang not in SUPPORTED_LANGUAGES:
        allowed_langs = ", ".join(sorted(SUPPORTED_LANGUAGES.keys()))
        raise ValueError(f"Unsupported language '{language}'. Expected one of: {allowed_langs}.")

    clean_question = (question or "").strip()
    if not clean_question:
        raise ValueError("Question or topic must be a non-empty string.")

    system_instruction = f"{BASE_SYSTEM_INSTRUCTION}\nLanguage Instruction: {SUPPORTED_LANGUAGES[clean_lang]}"
    user_prompt = PROMPT_TEMPLATES[clean_type].format(question=clean_question)

    context_blocks: list[str] = []
    if lesson_context and lesson_context.strip():
        context_blocks.append(f"Lesson Context:\n{lesson_context.strip()}")
    if extra_context and extra_context.strip():
        context_blocks.append(f"Additional Context:\n{extra_context.strip()}")

    if context_blocks:
        user_prompt = f"{user_prompt}\n\n" + "\n\n".join(context_blocks)

    return system_instruction, user_prompt
