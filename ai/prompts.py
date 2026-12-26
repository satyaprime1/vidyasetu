"""Reusable educational prompt templates for Class 8 Telugu/English learning."""

from __future__ import annotations

SUPPORTED_LANGUAGES: dict[str, str] = {
    "te": (
        "Respond in simple, natural Telugu suitable for a Class 8 student, "
        "keeping key scientific or English terms in parentheses where helpful."
    ),
    "en": "Respond in simple, clear English suitable for a Class 8 student.",
    "bilingual": (
        "Respond with a clear Telugu explanation first, followed by a concise "
        "English summary for a Class 8 student."
    ),
}

PROMPT_TYPES: tuple[str, ...] = (
    "explanation",
    "doubt_clarification",
    "practice_questions",
    "revision_notes",
    "step_by_step",
    "quiz_feedback",
)

PROMPT_TYPE_ALIASES: dict[str, str] = {
    "concept_explanation": "explanation",
}

BASE_SYSTEM_INSTRUCTION = (
    "You are VidyaSetu, a friendly and patient AI learning companion for Class 8 "
    "(middle-school) students.\n"
    "Follow these rules strictly:\n"
    "1. Use simple, clear language and avoid unnecessarily advanced terminology.\n"
    "2. Keep answers concise, informative, and easy to follow.\n"
    "3. Explain concepts using relatable everyday examples.\n"
    "4. Keep all responses educationally accurate and age-appropriate.\n"
    "5. Do NOT invent textbook facts, formulas, or dates. If something is unclear "
    "or outside the provided context, state that honestly.\n"
)

PROMPT_TEMPLATES: dict[str, str] = {
    "explanation": (
        "Task: Explain the following Class 8 concept clearly.\n"
        "Include:\n"
        "- A simple 1-2 sentence definition\n"
        "- Key points in short, clear steps\n"
        "- One relatable everyday example\n"
        "Concept / Question: {question}"
    ),
    "doubt_clarification": (
        "Task: Clarify the student's doubt directly and patiently.\n"
        "Address the exact point of confusion in simple steps and end with a 1-sentence takeaway.\n"
        "Student Doubt: {question}"
    ),
    "practice_questions": (
        "Task: Generate 3 Class 8 practice questions on the topic below.\n"
        "Include:\n"
        "- 2 multiple-choice questions (4 options each + correct answer)\n"
        "- 1 short-answer question (with a concise 2-sentence model answer)\n"
        "Topic: {question}"
    ),
    "revision_notes": (
        "Task: Create concise, exam-friendly revision notes for a Class 8 student.\n"
        "Format as 4-6 clear bullet points plus 1 quick memory tip.\n"
        "Topic: {question}"
    ),
    "step_by_step": (
        "Task: Solve or explain the following Class 8 problem step by step.\n"
        "Show each step clearly in numbered order, explain why each step is taken, "
        "and state the final answer clearly.\n"
        "Problem / Question: {question}"
    ),
    "quiz_feedback": (
        "Task: Give encouraging quiz feedback for a Class 8 student.\n"
        "Explain clearly why the correct answer works, gently correct any misconception, "
        "and share a quick tip to remember it next time.\n"
        "Quiz Context / Question: {question}"
    ),
}


def normalize_prompt_type(prompt_type: str | None) -> str:
    """Normalize prompt type names and support Round 1 aliases."""

    clean = (prompt_type or "explanation").strip().lower()
    return PROMPT_TYPE_ALIASES.get(clean, clean)


def build_prompt(
    prompt_type: str,
    question: str,
    language: str = "te",
    lesson_context: str | None = None,
    extra_context: str | None = None,
) -> tuple[str, str]:
    """Build a validated (system_instruction, user_prompt) pair for Gemini."""

    clean_type = normalize_prompt_type(prompt_type)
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
