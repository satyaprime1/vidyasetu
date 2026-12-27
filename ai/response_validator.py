"""Strict validation for AI-generated explanations, quizzes, notes, and step-by-step outputs."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from ai.language_handler import SUPPORTED_LANGUAGES

VALID_DIFFICULTIES = {"easy", "medium", "hard", "challenging"}


def strip_markdown_json_fence(raw_text: str) -> str:
    """Strip optional ```json ... ``` fences from model output."""

    text = (raw_text or "").strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else text


def parse_json_strict(raw_text: str) -> Any:
    """Parse JSON safely; raises ValueError on malformed JSON."""

    cleaned = strip_markdown_json_fence(raw_text)
    if not cleaned:
        raise ValueError("Empty JSON response.")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON from AI: {exc.msg}") from exc


def validate_concept_explanation(data: Any) -> dict[str, Any]:
    """Validate structured concept explanation fields."""

    if not isinstance(data, dict):
        raise ValueError("Concept explanation must be a JSON object.")
    for field in ("topic", "simple_explanation", "real_life_example", "summary"):
        if not str(data.get(field) or "").strip():
            raise ValueError(f"Concept explanation missing non-empty '{field}'.")
    key_points = data.get("key_points")
    if not isinstance(key_points, list) or len(key_points) == 0:
        raise ValueError("Concept explanation 'key_points' must be a non-empty list.")
    return data


def validate_mcq_list(items: Any) -> list[dict[str, Any]]:
    """Validate structured multiple-choice questions (4 options, valid answer, explanation, difficulty)."""

    if not isinstance(items, list) or len(items) == 0:
        raise ValueError("Quiz output must be a non-empty list of questions.")

    validated: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_questions: set[str] = set()

    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Question {idx} must be a JSON object.")

        question = str(item.get("question") or "").strip()
        options = item.get("options")
        correct_answer = item.get("correct_answer")
        explanation = str(item.get("explanation") or "").strip()
        difficulty = str(item.get("difficulty") or "medium").strip().lower()
        topic = str(item.get("topic") or "").strip()

        if not question:
            raise ValueError(f"Question {idx} is missing non-empty 'question'.")

        norm_q = re.sub(r"\s+", " ", question.lower())
        if norm_q in seen_questions:
            raise ValueError(f"Duplicate question detected in quiz at item {idx}.")
        seen_questions.add(norm_q)

        raw_qid = str(item.get("question_id") or "").strip()
        question_id = raw_qid or f"q-{hashlib.sha256(norm_q.encode('utf-8')).hexdigest()[:8]}"
        if question_id in seen_ids:
            raise ValueError(f"Duplicate question_id '{question_id}' in quiz.")
        seen_ids.add(question_id)

        if not isinstance(options, list) or len(options) != 4 or any(not str(o).strip() for o in options):
            raise ValueError(f"Question {idx} must have exactly 4 non-empty options.")
        clean_options = [str(o).strip() for o in options]
        if len({o.lower() for o in clean_options}) != 4:
            raise ValueError(f"Question {idx} options must be 4 distinct choices.")

        if not isinstance(correct_answer, str) or correct_answer.strip() not in clean_options:
            raise ValueError(f"Question {idx} 'correct_answer' must match one of the 4 options.")
        if not explanation:
            raise ValueError(f"Question {idx} is missing 'explanation'.")
        if difficulty not in VALID_DIFFICULTIES:
            raise ValueError(f"Question {idx} has invalid difficulty '{difficulty}'.")
        if not topic:
            raise ValueError(f"Question {idx} is missing 'topic'.")

        validated.append(
            {
                "question_id": question_id,
                "question": question,
                "options": clean_options,
                "correct_answer": correct_answer.strip(),
                "explanation": explanation,
                "difficulty": difficulty,
                "topic": topic,
            }
        )

    return validated


def validate_revision_notes(data: Any) -> dict[str, Any]:
    """Validate structured revision notes fields."""

    if not isinstance(data, dict):
        raise ValueError("Revision notes must be a JSON object.")
    required_str = ("chapter_summary", "quick_revision")
    required_list = ("important_definitions", "key_concepts", "important_points")

    for field in required_str:
        if not str(data.get(field) or "").strip():
            raise ValueError(f"Revision notes missing non-empty '{field}'.")
    for field in required_list:
        val = data.get(field)
        if not isinstance(val, list) or len(val) == 0:
            raise ValueError(f"Revision notes '{field}' must be a non-empty list.")
    return data


def validate_step_by_step(data: Any) -> dict[str, Any]:
    """Validate structured step-by-step solution fields."""

    if not isinstance(data, dict):
        raise ValueError("Step-by-step output must be a JSON object.")
    for field in ("problem_understanding", "final_answer", "explanation"):
        if not str(data.get(field) or "").strip():
            raise ValueError(f"Step-by-step output missing non-empty '{field}'.")
    steps = data.get("solution_steps")
    if not isinstance(steps, list) or len(steps) == 0:
        raise ValueError("Step-by-step output 'solution_steps' must be a non-empty list.")
    return data


def validate_ai_response_payload(payload: dict[str, Any]) -> None:
    """Validate outgoing AIResponse dictionary structure before returning."""

    required_keys = {"success", "source", "language", "response_type", "response", "error"}
    missing = required_keys - set(payload.keys())
    if missing:
        raise ValueError(f"AI response missing required fields: {sorted(missing)}")

    if payload["language"] not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Invalid response language '{payload['language']}'.")

    if payload["success"]:
        if not isinstance(payload["response"], str) or not payload["response"].strip():
            raise ValueError("Successful AI response must have non-empty 'response'.")
        if payload["source"] not in {"gemini", "local_cache", "local_content", "predefined"}:
            raise ValueError(f"Invalid success source '{payload['source']}'.")
    else:
        if not isinstance(payload["error"], dict) or not payload["error"].get("code"):
            raise ValueError("Failed AI response must include an error object with 'code'.")
