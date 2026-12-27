"""Context-aware educational prompt engine for Class 8 Telugu/English tutoring."""

from __future__ import annotations

from ai.context_manager import LearningContext
from ai.language_handler import SUPPORTED_LANGUAGES
from ai.terminology_manager import format_terminology_hint

PROMPT_TYPES: tuple[str, ...] = (
    "explanation",
    "doubt_clarification",
    "practice_questions",
    "revision_notes",
    "step_by_step",
    "real_life_example",
    "quiz_feedback",
    "chapter_summary",
)

PROMPT_TYPE_ALIASES: dict[str, str] = {
    "concept_explanation": "explanation",
    "explain_simply": "explanation",
    "summarize": "chapter_summary",
    "example": "real_life_example",
}

BASE_SYSTEM_INSTRUCTION = (
    "You are VidyaSetu, an educational tutor for Class {class_level} (middle-school) students.\n"
    "Follow these rules strictly:\n"
    "1. Use simple, age-appropriate language and avoid unnecessarily advanced terminology.\n"
    "2. Explain ideas clearly with relatable everyday examples and analogies.\n"
    "3. Keep responses concise, informative, and focused on the student's topic.\n"
    "4. Preserve mathematical notation and scientific terminology accurately.\n"
    "5. Use any supplied lesson context as helpful background, and use accurate scientific and "
    "mathematical knowledge to directly answer the student's actual question—even when it "
    "compares or connects to related concepts outside the short lesson summary. Only state "
    "that information is missing if the question asks about private/specific local text not provided.\n"
    "6. Keep every explanation small, crisp, and easy to scan (2-4 short bullet points or steps, "
    "under ~120 words unless asked for detail). Never wrap math in $...$ or use \\times; write "
    "clean readable math using Unicode symbols (×, ÷, ², ³, √, =) so it displays cleanly.\n"
)

PROMPT_TEMPLATES: dict[str, str] = {
    "explanation": (
        "Task: Answer the student's question directly and clearly for a Class {class_level} student.\n"
        "- Directly address what the student actually asked (including comparisons, formulas, or misconceptions).\n"
        "- Explain clearly in simple steps with a relatable real-life example when helpful.\n"
        "- End with a brief 1-sentence takeaway.\n"
        "Question / Concept: {question}"
    ),
    "doubt_clarification": (
        "Task: Clarify the student's doubt directly and patiently.\n"
        "Address the exact point of confusion in simple steps and end with a clear takeaway.\n"
        "Student Doubt: {question}"
    ),
    "practice_questions": (
        "Task: Generate Class {class_level} multiple-choice practice questions as a JSON array.\n"
        "Each item MUST contain keys: question, options (array of exactly 4 strings), "
        "correct_answer (exact string matching one option), explanation, difficulty (easy|medium|hard), topic.\n"
        "Return ONLY valid JSON.\n"
        "Topic: {question}"
    ),
    "revision_notes": (
        "Task: Create Class {class_level} revision notes for the topic below.\n"
        "Include: Chapter summary, Important definitions, Key concepts, Important points, and a Quick revision tip.\n"
        "Topic: {question}"
    ),
    "step_by_step": (
        "Task: Solve or explain the problem below step by step for a Class {class_level} student.\n"
        "Include: Problem understanding, Numbered solution steps, Final answer, and Short explanation.\n"
        "Problem / Question: {question}"
    ),
    "real_life_example": (
        "Task: Give 2 relatable, everyday real-life examples for a Class {class_level} student "
        "to understand the concept below, and briefly connect each example back to the rule.\n"
        "Concept: {question}"
    ),
    "quiz_feedback": (
        "Task: Provide encouraging quiz feedback for a Class {class_level} student.\n"
        "Explain why the correct answer works, gently correct any misconception, and share a memory tip.\n"
        "Quiz Context: {question}"
    ),
    "chapter_summary": (
        "Task: Summarize the Class {class_level} chapter or lesson clearly.\n"
        "Include main ideas, key terms, and 3 quick takeaway bullets.\n"
        "Chapter / Topic: {question}"
    ),
}


def normalize_prompt_type(prompt_type: str | None) -> str:
    """Normalize prompt type names and support Round 1/3 aliases."""

    clean = (prompt_type or "explanation").strip().lower()
    return PROMPT_TYPE_ALIASES.get(clean, clean)


def build_prompt(
    prompt_type: str,
    question: str,
    language: str = "te",
    lesson_context: str | None = None,
    extra_context: str | None = None,
    learning_context: LearningContext | None = None,
) -> tuple[str, str]:
    """Build a validated, context-aware (system_instruction, user_prompt) pair."""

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

    class_level = learning_context.class_level if learning_context else 8
    system_base = BASE_SYSTEM_INSTRUCTION.format(class_level=class_level)
    system_instruction = f"{system_base}\nLanguage Instruction: {SUPPORTED_LANGUAGES[clean_lang]}"
    user_prompt = PROMPT_TEMPLATES[clean_type].format(class_level=class_level, question=clean_question)

    context_blocks: list[str] = []
    if learning_context is not None:
        meta_parts: list[str] = []
        if learning_context.subject:
            meta_parts.append(f"Subject: {learning_context.subject}")
        if learning_context.chapter:
            meta_parts.append(f"Chapter: {learning_context.chapter}")
        if learning_context.lesson_id:
            meta_parts.append(f"Lesson ID: {learning_context.lesson_id}")
        if meta_parts:
            context_blocks.append("Learning Metadata:\n" + "\n".join(meta_parts))
        if learning_context.lesson_content and learning_context.lesson_content.strip():
            context_blocks.append(
                "Current Lesson Context (use as background, while directly answering the student's question):\n"
                + learning_context.lesson_content.strip()
            )
        if learning_context.conversation_history:
            history_lines = [
                f"- {turn['role']}: {turn['content']}"
                for turn in learning_context.conversation_history
            ]
            context_blocks.append("Recent Conversation Context:\n" + "\n".join(history_lines))
        if learning_context.learning_progress:
            context_blocks.append(
                f"Student Progress Summary: {learning_context.learning_progress}"
            )

    if lesson_context and lesson_context.strip():
        context_blocks.append(f"Lesson Context:\n{lesson_context.strip()}")
    if extra_context and extra_context.strip():
        context_blocks.append(f"Additional Context:\n{extra_context.strip()}")

    subject = learning_context.subject if learning_context else None
    term_hint = format_terminology_hint(clean_question, subject=subject)
    if term_hint:
        context_blocks.append(term_hint)

    if context_blocks:
        user_prompt = f"{user_prompt}\n\n" + "\n\n".join(context_blocks)

    return system_instruction, user_prompt
