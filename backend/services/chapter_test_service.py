"""Chapter-wise textbook test generator (10 Easy, 5 Medium, 5 Hard) with persistent cache."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

TEXTBOOKS_DATA_DIR = BACKEND_DIR / "data" / "textbooks"
TESTS_CACHE_PATH = TEXTBOOKS_DATA_DIR / "chapter_tests.json"

TARGET_COUNTS = {
    "easy": 10,
    "medium": 5,
    "hard": 5,
}
TOTAL_QUESTIONS = sum(TARGET_COUNTS.values())  # 20


def load_tests_cache() -> dict[str, Any]:
    if not TESTS_CACHE_PATH.exists():
        return {"tests": {}}
    try:
        data = json.loads(TESTS_CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("tests"), dict):
            return data
    except Exception:
        pass
    return {"tests": {}}


def save_tests_cache(cache: dict[str, Any]) -> None:
    TEXTBOOKS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = TESTS_CACHE_PATH.with_suffix(".tmp")
    tmp_path.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    os.replace(tmp_path, TESTS_CACHE_PATH)


def cache_key(book_id: str, chapter_id: str, language: str = "en") -> str:
    norm_lang = "te" if language == "te" else "en"
    return f"{book_id}::{chapter_id}::{norm_lang}"


def build_chapter_context_text(book: dict[str, Any], chapter: dict[str, Any], max_chars: int = 9000) -> str:
    parts = [
        f"Textbook: {book.get('title', '')} ({book.get('subject', '')}, {book.get('grade', '')})",
        f"Chapter: {chapter.get('title', '')}",
        "Topics:",
    ]
    used = sum(len(p) for p in parts)
    for topic in chapter.get("topics", []):
        title = topic.get("title", "").strip()
        summary = topic.get("summary", "").strip()
        content = topic.get("content", "").strip()
        snippet = content[:900] if content else summary
        chunk = f"\n- {title}: {snippet}"
        if used + len(chunk) > max_chars:
            break
        parts.append(chunk)
        used += len(chunk)
    return "\n".join(parts).strip()


def _extract_json_array_or_object(raw_text: str) -> Any:
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    # Remove trailing commas before } or ] that models occasionally emit
    repaired = re.sub(r",\s*([}\]])", r"\1", cleaned)
    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        start = repaired.find("{")
        end = repaired.rfind("}")
        if start != -1 and end > start:
            return json.loads(repaired[start : end + 1])
        raise


def validate_and_normalize_questions(raw_payload: Any, chapter_id: str) -> list[dict[str, Any]]:
    raw_list = (
        raw_payload.get("questions")
        if isinstance(raw_payload, dict)
        else raw_payload
    )
    if not isinstance(raw_list, list):
        raise ValueError("AI output did not contain a 'questions' list.")

    normalized: list[dict[str, Any]] = []
    seen_prompts: set[str] = set()

    for item in raw_list:
        if not isinstance(item, dict):
            continue
        q_text = str(item.get("question") or "").strip()
        if not q_text:
            continue
        prompt_key = q_text.lower()
        if prompt_key in seen_prompts:
            continue

        options = item.get("options")
        if not isinstance(options, list) or len(options) != 4:
            continue
        clean_opts = [str(o).strip() for o in options]
        if any(not o for o in clean_opts) or len(set(clean_opts)) != 4:
            continue

        correct_idx = item.get("correctIndex")
        if isinstance(correct_idx, bool) or not isinstance(correct_idx, int):
            raw_ans = item.get("correct_index", item.get("correctAnswerIndex"))
            if isinstance(raw_ans, int) and not isinstance(raw_ans, bool):
                correct_idx = raw_ans
            else:
                ans_text = str(item.get("answer") or item.get("correct_answer") or "").strip()
                correct_idx = clean_opts.index(ans_text) if ans_text in clean_opts else -1

        if not (0 <= correct_idx < 4):
            continue

        diff = str(item.get("difficulty") or "easy").strip().lower()
        if diff not in TARGET_COUNTS:
            diff = "easy"

        explanation = str(item.get("explanation") or "").strip()
        if not explanation:
            explanation = f"The correct answer is: {clean_opts[correct_idx]}."

        seen_prompts.add(prompt_key)
        normalized.append(
            {
                "id": f"{chapter_id}_q{len(normalized) + 1}",
                "difficulty": diff,
                "question": q_text,
                "options": clean_opts,
                "correctIndex": correct_idx,
                "explanation": explanation,
            }
        )

    # Sort deterministically: 10 easy -> 5 medium -> 5 hard
    order = {"easy": 0, "medium": 1, "hard": 2}
    normalized.sort(key=lambda q: order.get(q["difficulty"], 9))

    if len(normalized) < 15:
        raise ValueError(f"Expected ~20 valid questions, got only {len(normalized)}.")

    # Trim excess per difficulty if AI returned extras, keeping exact target order
    capped: list[dict[str, Any]] = []
    counts = {"easy": 0, "medium": 0, "hard": 0}
    for q in normalized:
        d = q["difficulty"]
        if counts[d] < TARGET_COUNTS[d]:
            counts[d] += 1
            capped.append({**q, "id": f"{chapter_id}_{d}_{counts[d]}"})

    # If any bucket is slightly short but extras exist, backfill cleanly
    if len(capped) < TOTAL_QUESTIONS:
        used_texts = {q["question"].lower() for q in capped}
        for q in normalized:
            if len(capped) >= TOTAL_QUESTIONS:
                break
            if q["question"].lower() not in used_texts:
                used_texts.add(q["question"].lower())
                capped.append({**q, "id": f"{chapter_id}_q{len(capped) + 1}"})

    return capped


def generate_chapter_test_with_gemini(
    book: dict[str, Any],
    chapter: dict[str, Any],
    language: str = "en",
    timeout_seconds: float = 30.0,
) -> dict[str, Any]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    from google import genai
    from google.genai import types

    context_text = build_chapter_context_text(book, chapter)
    lang_instruction = (
        "Write ALL questions, options, and step-by-step explanations in simple, clear Telugu (తెలుగు) suitable for Class 8 students. Keep mathematical formulas, numbers, and scientific symbols standard."
        if language == "te"
        else "Write ALL questions, options, and step-by-step explanations in simple, clear English suitable for Class 8/NCERT students."
    )

    system_instruction = (
        "You are an expert school teacher creating a chapter-wise multiple-choice practice test strictly grounded in the provided textbook chapter. "
        "Return ONLY valid JSON matching the exact schema requested. Every question must have 4 distinct options, one unambiguously correct answer, "
        "and a clear, concise solved explanation showing how to arrive at the answer. "
        "For math notation, use clean Unicode symbols (√2, √3, ×, ÷, ≠, ≤, ≥, π, θ, ±) and standard exponents like x^2, ax^3 + bx^2 + cx + d = 0, or 2^2 × 5 × 7 — never write 'sqrt(...)' or raw LaTeX delimiters like \\\\(...\\\\) or \\\\rightarrow."
    )

    user_prompt = f"""Generate a chapter-wise MCQ test with EXACTLY 20 questions:
- 10 "easy" questions (basic definitions, recall, simple direct facts)
- 5 "medium" questions (conceptual understanding, 1-step application or calculation)
- 5 "hard" questions (multi-step reasoning, problem-solving, analytical questions)

{lang_instruction}

TEXTBOOK CHAPTER CONTENT:
{context_text}

Return ONLY this JSON object:
{{
  "questions": [
    {{
      "difficulty": "easy",
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correctIndex": 0,
      "explanation": "Clear solved step-by-step explanation."
    }}
  ]
}}
"""

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
    )
    last_err: Exception | None = None
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.3 if attempt else 0.4,
                    response_mime_type="application/json",
                    max_output_tokens=6000,
                ),
            )
            parsed = _extract_json_array_or_object(response.text or "")
            questions = validate_and_normalize_questions(parsed, chapter["id"])
            break
        except Exception as exc:
            last_err = exc
            err_s = str(exc)
            if attempt == 0 and (
                isinstance(exc, (json.JSONDecodeError, ValueError))
                or "503" in err_s
                or "UNAVAILABLE" in err_s
            ):
                continue
            raise
    else:
        raise last_err or RuntimeError("Failed to generate chapter test")

    counts = {"easy": 0, "medium": 0, "hard": 0}
    for q in questions:
        counts[q["difficulty"]] = counts.get(q["difficulty"], 0) + 1

    return {
        "id": f"test_{book['id']}_{chapter['id']}_{language}",
        "book_id": book["id"],
        "book_title": book.get("title", ""),
        "subject": book.get("subject", "General"),
        "grade": book.get("grade", "Class 8"),
        "chapter_id": chapter["id"],
        "chapter_title": chapter.get("title", ""),
        "language": "te" if language == "te" else "en",
        "counts": counts,
        "total_questions": len(questions),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": model_name,
        "questions": questions,
    }


def get_or_generate_chapter_test(
    book: dict[str, Any],
    chapter: dict[str, Any],
    language: str = "en",
    force_refresh: bool = False,
) -> tuple[dict[str, Any], str]:
    key = cache_key(book["id"], chapter["id"], language)
    cache = load_tests_cache()
    existing = cache["tests"].get(key)
    if existing and not force_refresh:
        return existing, "cached_ai"

    test_payload = generate_chapter_test_with_gemini(book, chapter, language=language)
    cache["tests"][key] = test_payload
    save_tests_cache(cache)
    return test_payload, "live_ai"
