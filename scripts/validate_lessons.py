"""Validate VidyaSetu sample lesson data against the project schema."""

import json
import re
import sys
from pathlib import Path

DEFAULT_LESSONS_PATH = Path(__file__).resolve().parent.parent / "sample_data" / "lessons.json"

REQUIRED_TOP_LEVEL_TYPES = {
    "schemaVersion": str,
    "dataset": str,
    "isIllustrativeSample": bool,
    "contentNotice": str,
    "offlineReady": bool,
    "externalDependencies": list,
    "lessons": list,
}

REQUIRED_LESSON_TYPES = {
    "lessonId": str,
    "translationGroupId": str,
    "schemaVersion": str,
    "grade": int,
    "subject": str,
    "topic": str,
    "language": str,
    "languageCode": str,
    "title": str,
    "shortDescription": str,
    "difficulty": str,
    "estimatedMinutes": int,
    "isIllustrativeSample": bool,
    "contentNotice": str,
    "offlineReady": bool,
    "requiresInternet": bool,
    "externalDependencies": list,
    "tags": list,
    "learningObjectives": list,
    "contentSections": list,
    "keyConcepts": list,
    "realLifeExamples": list,
    "summary": str,
    "practiceQuestions": list,
    "version": str,
    "last_verified_date": str,
    "offline_cache_priority": str,
    "estimated_size_bytes": int,
}

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")
EXTERNAL_URL_RE = re.compile(r"https?://|www\.", re.IGNORECASE)


def schema_signature(value):
    """Return a recursive key-and-type signature for schema comparison."""
    if isinstance(value, dict):
        return {key: schema_signature(val) for key, val in sorted(value.items())}
    if isinstance(value, list):
        return [schema_signature(value[0])] if value else []
    return type(value).__name__


def validate_non_empty_str(value, label, errors):
    """Verify that value is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} must be a non-empty string.")


def validate_lesson(lesson, index, errors):
    """Validate a single lesson object's fields, types, and quiz integrity."""
    prefix = f"lessons[{index}]"
    if not isinstance(lesson, dict):
        errors.append(f"{prefix} must be a JSON object.")
        return

    for field, expected_type in REQUIRED_LESSON_TYPES.items():
        if field not in lesson:
            errors.append(f"{prefix} missing required field '{field}'.")
            continue
        val = lesson[field]
        # Note: in Python, bool is a subclass of int, so reject bool for int fields.
        if expected_type is int and isinstance(val, bool):
            errors.append(f"{prefix}.{field} must be an integer, not boolean.")
        elif not isinstance(val, expected_type):
            errors.append(
                f"{prefix}.{field} must be {expected_type.__name__}, got {type(val).__name__}."
            )

    if errors:
        return

    for str_field in (
        "lessonId",
        "translationGroupId",
        "schemaVersion",
        "subject",
        "topic",
        "language",
        "languageCode",
        "title",
        "shortDescription",
        "difficulty",
        "contentNotice",
        "summary",
    ):
        validate_non_empty_str(lesson[str_field], f"{prefix}.{str_field}", errors)

    if lesson["grade"] <= 0:
        errors.append(f"{prefix}.grade must be a positive integer.")
    if lesson["estimatedMinutes"] <= 0:
        errors.append(f"{prefix}.estimatedMinutes must be a positive integer.")
    if lesson["estimated_size_bytes"] <= 0:
        errors.append(f"{prefix}.estimated_size_bytes must be a positive integer.")
    if lesson["offline_cache_priority"] not in {"high", "medium", "low"}:
        errors.append(f"{prefix}.offline_cache_priority must be high, medium, or low.")
    validate_non_empty_str(lesson["version"], f"{prefix}.version", errors)
    validate_non_empty_str(lesson["last_verified_date"], f"{prefix}.last_verified_date", errors)
    if lesson["isIllustrativeSample"] is not True:
        errors.append(f"{prefix}.isIllustrativeSample must be true.")
    if lesson["offlineReady"] is not True:
        errors.append(f"{prefix}.offlineReady must be true.")
    if lesson["requiresInternet"] is not False:
        errors.append(f"{prefix}.requiresInternet must be false.")
    if lesson["externalDependencies"]:
        errors.append(f"{prefix}.externalDependencies must be empty for offline use.")

    if not lesson["tags"] or not all(isinstance(t, str) and t.strip() for t in lesson["tags"]):
        errors.append(f"{prefix}.tags must be a non-empty list of strings.")
    if not lesson["learningObjectives"] or not all(
        isinstance(o, str) and o.strip() for o in lesson["learningObjectives"]
    ):
        errors.append(f"{prefix}.learningObjectives must be a non-empty list of strings.")

    if not lesson["contentSections"]:
        errors.append(f"{prefix}.contentSections must not be empty.")
    for s_idx, section in enumerate(lesson["contentSections"]):
        s_prefix = f"{prefix}.contentSections[{s_idx}]"
        if not isinstance(section, dict):
            errors.append(f"{s_prefix} must be an object.")
            continue
        if set(section.keys()) != {"sectionId", "heading", "body", "keyPoints"}:
            errors.append(f"{s_prefix} has unexpected or missing keys.")
            continue
        validate_non_empty_str(section["sectionId"], f"{s_prefix}.sectionId", errors)
        validate_non_empty_str(section["heading"], f"{s_prefix}.heading", errors)
        validate_non_empty_str(section["body"], f"{s_prefix}.body", errors)
        if not isinstance(section["keyPoints"], list) or not section["keyPoints"]:
            errors.append(f"{s_prefix}.keyPoints must be a non-empty list.")
        elif not all(isinstance(kp, str) and kp.strip() for kp in section["keyPoints"]):
            errors.append(f"{s_prefix}.keyPoints entries must be non-empty strings.")

    if not lesson["keyConcepts"]:
        errors.append(f"{prefix}.keyConcepts must not be empty.")
    for c_idx, concept in enumerate(lesson["keyConcepts"]):
        c_prefix = f"{prefix}.keyConcepts[{c_idx}]"
        if not isinstance(concept, dict) or set(concept.keys()) != {"term", "definition"}:
            errors.append(f"{c_prefix} must contain exactly 'term' and 'definition'.")
            continue
        validate_non_empty_str(concept["term"], f"{c_prefix}.term", errors)
        validate_non_empty_str(concept["definition"], f"{c_prefix}.definition", errors)

    if not lesson["realLifeExamples"] or not all(
        isinstance(ex, str) and ex.strip() for ex in lesson["realLifeExamples"]
    ):
        errors.append(f"{prefix}.realLifeExamples must be a non-empty list of strings.")

    questions = lesson["practiceQuestions"]
    if len(questions) != 3:
        errors.append(f"{prefix}.practiceQuestions must contain exactly 3 questions.")
    q_ids = set()
    for q_idx, q in enumerate(questions):
        q_prefix = f"{prefix}.practiceQuestions[{q_idx}]"
        expected_q_keys = {
            "questionId",
            "type",
            "question",
            "options",
            "correctAnswerIndex",
            "correctAnswer",
            "explanation",
        }
        if not isinstance(q, dict) or set(q.keys()) != expected_q_keys:
            errors.append(f"{q_prefix} has missing or unexpected keys.")
            continue
        validate_non_empty_str(q["questionId"], f"{q_prefix}.questionId", errors)
        if q["questionId"] in q_ids:
            errors.append(f"{q_prefix}.questionId '{q['questionId']}' is duplicated.")
        q_ids.add(q["questionId"])
        validate_non_empty_str(q["type"], f"{q_prefix}.type", errors)
        validate_non_empty_str(q["question"], f"{q_prefix}.question", errors)
        validate_non_empty_str(q["correctAnswer"], f"{q_prefix}.correctAnswer", errors)
        validate_non_empty_str(q["explanation"], f"{q_prefix}.explanation", errors)
        options = q["options"]
        if not isinstance(options, list) or len(options) != 4:
            errors.append(f"{q_prefix}.options must contain exactly 4 options.")
            continue
        if not all(isinstance(opt, str) and opt.strip() for opt in options):
            errors.append(f"{q_prefix}.options must all be non-empty strings.")
        idx = q["correctAnswerIndex"]
        if isinstance(idx, bool) or not isinstance(idx, int) or not (0 <= idx < len(options)):
            errors.append(f"{q_prefix}.correctAnswerIndex must be an integer in [0, 3].")
        elif q["correctAnswer"] != options[idx]:
            errors.append(
                f"{q_prefix}.correctAnswer does not match options[{idx}]."
            )

    if lesson.get("languageCode") == "te" or lesson.get("language") == "Telugu":
        telugu_text = " ".join(
            [
                lesson["topic"],
                lesson["title"],
                lesson["shortDescription"],
                lesson["contentNotice"],
                lesson["summary"],
                *lesson["learningObjectives"],
                *(
                    f"{s['heading']} {s['body']} {' '.join(s['keyPoints'])}"
                    for s in lesson["contentSections"]
                ),
                *(f"{c['term']} {c['definition']}" for c in lesson["keyConcepts"]),
                *(
                    f"{q['question']} {' '.join(q['options'])} {q['correctAnswer']} {q['explanation']}"
                    for q in lesson["practiceQuestions"]
                ),
            ]
        )
        if not TELUGU_UNICODE_RE.search(telugu_text):
            errors.append(f"{prefix} is marked Telugu but contains no Telugu Unicode characters.")


def validate_lessons_file(path: Path = DEFAULT_LESSONS_PATH):
    """Validate the lessons JSON file and return (is_valid, messages)."""
    errors = []
    if not path.exists():
        return False, [f"Lessons file not found: {path}"]

    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return False, [f"Failed to read {path}: {exc}"]

    if "\ufffd" in raw_text:
        errors.append("File contains Unicode replacement character (U+FFFD).")

    if EXTERNAL_URL_RE.search(raw_text):
        errors.append("File contains external URL references, breaking offline-only constraint.")

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return False, [f"Invalid JSON syntax: {exc}"]

    if not isinstance(data, dict):
        return False, ["Root JSON value must be an object."]

    for field, expected_type in REQUIRED_TOP_LEVEL_TYPES.items():
        if field not in data:
            errors.append(f"Missing top-level field '{field}'.")
        elif not isinstance(data[field], expected_type):
            errors.append(
                f"Top-level '{field}' must be {expected_type.__name__}, got {type(data[field]).__name__}."
            )

    if errors:
        return False, errors

    if data["isIllustrativeSample"] is not True:
        errors.append("Top-level 'isIllustrativeSample' must be true.")
    if data["offlineReady"] is not True:
        errors.append("Top-level 'offlineReady' must be true.")
    if data["externalDependencies"]:
        errors.append("Top-level 'externalDependencies' must be empty.")

    lessons = data["lessons"]
    if len(lessons) < 2:
        errors.append(f"Expected at least 2 lessons, found {len(lessons)}.")

    for idx, lesson in enumerate(lessons):
        validate_lesson(lesson, idx, errors)

    lesson_ids = [lesson.get("lessonId") for lesson in lessons if isinstance(lesson, dict)]
    if len(lesson_ids) != len(set(lesson_ids)):
        errors.append(f"Duplicate lessonId values detected: {lesson_ids}")

    if len(lessons) >= 2 and not errors:
        base_schema = schema_signature(lessons[0])
        for idx, lesson in enumerate(lessons[1:], start=1):
            if schema_signature(lesson) != base_schema:
                errors.append(f"lessons[{idx}] schema does not match lessons[0].")

    if errors:
        return False, errors

    info = [
        f"[PASS] Validated {path.name} ({len(lessons)} lessons, {len(raw_text.encode('utf-8'))} bytes).",
        f"[PASS] Unique lesson IDs: {', '.join(lesson_ids)}",
        "[PASS] Schema consistency, quiz integrity, offline constraints, and Telugu Unicode checks passed.",
    ]
    return True, info


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LESSONS_PATH
    ok, messages = validate_lessons_file(target)
    for msg in messages:
        prefix = "" if ok else "[FAIL] "
        print(f"{prefix}{msg}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
