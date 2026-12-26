"""Validate VidyaSetu quiz question bank against schema and lesson references."""

import json
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
DEFAULT_LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"

REQUIRED_TOP_LEVEL_TYPES = {
    "schemaVersion": str,
    "dataset": str,
    "isIllustrativeSample": bool,
    "contentNotice": str,
    "offlineReady": bool,
    "externalDependencies": list,
    "questions": list,
}

REQUIRED_QUESTION_TYPES = {
    "questionId": str,
    "lessonId": str,
    "translationGroupId": str,
    "grade": int,
    "subject": str,
    "topic": str,
    "language": str,
    "languageCode": str,
    "difficulty": str,
    "type": str,
    "question": str,
    "options": list,
    "correctAnswerIndex": int,
    "correctAnswer": str,
    "explanation": str,
    "isIllustrativeSample": bool,
    "offlineReady": bool,
}

VALID_DIFFICULTIES = {"easy", "medium", "challenging"}
VALID_LANGUAGES = {("English", "en"), ("Telugu", "te")}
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


def load_lesson_index(lessons_path: Path):
    """Load lessons.json and return a mapping of lessonId -> lesson dict."""
    if not lessons_path.exists():
        return None, f"Referenced lessons file not found: {lessons_path}"
    try:
        data = json.loads(lessons_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"Failed to load {lessons_path}: {exc}"
    lessons = data.get("lessons", [])
    return {
        lesson["lessonId"]: lesson
        for lesson in lessons
        if isinstance(lesson, dict) and "lessonId" in lesson
    }, None


def validate_question(question, index, lesson_index, errors):
    """Validate a single quiz question object."""
    prefix = f"questions[{index}]"
    if not isinstance(question, dict):
        errors.append(f"{prefix} must be a JSON object.")
        return

    for field, expected_type in REQUIRED_QUESTION_TYPES.items():
        if field not in question:
            errors.append(f"{prefix} missing required field '{field}'.")
            continue
        val = question[field]
        if expected_type is int and isinstance(val, bool):
            errors.append(f"{prefix}.{field} must be an integer, not boolean.")
        elif not isinstance(val, expected_type):
            errors.append(
                f"{prefix}.{field} must be {expected_type.__name__}, got {type(val).__name__}."
            )

    if errors:
        return

    for str_field in (
        "questionId",
        "lessonId",
        "translationGroupId",
        "subject",
        "topic",
        "language",
        "languageCode",
        "difficulty",
        "type",
        "question",
        "correctAnswer",
        "explanation",
    ):
        validate_non_empty_str(question[str_field], f"{prefix}.{str_field}", errors)

    if question["difficulty"] not in VALID_DIFFICULTIES:
        errors.append(
            f"{prefix}.difficulty '{question['difficulty']}' must be one of {sorted(VALID_DIFFICULTIES)}."
        )

    lang_pair = (question["language"], question["languageCode"])
    if lang_pair not in VALID_LANGUAGES:
        errors.append(
            f"{prefix} has invalid language/languageCode pair {lang_pair}."
        )

    options = question["options"]
    if len(options) != 4:
        errors.append(f"{prefix}.options must contain exactly 4 options.")
    elif not all(isinstance(opt, str) and opt.strip() for opt in options):
        errors.append(f"{prefix}.options must all be non-empty strings.")

    idx = question["correctAnswerIndex"]
    if not (0 <= idx < len(options)):
        errors.append(f"{prefix}.correctAnswerIndex {idx} is out of range.")
    elif options and question["correctAnswer"] != options[idx]:
        errors.append(
            f"{prefix}.correctAnswer does not match options[{idx}]."
        )

    lesson_id = question["lessonId"]
    if lesson_id not in lesson_index:
        errors.append(f"{prefix}.lessonId '{lesson_id}' does not exist in lessons.json.")
    else:
        ref_lesson = lesson_index[lesson_id]
        if ref_lesson.get("languageCode") != question["languageCode"]:
            errors.append(
                f"{prefix}.languageCode '{question['languageCode']}' does not match "
                f"referenced lesson '{lesson_id}' ({ref_lesson.get('languageCode')})."
            )
        if ref_lesson.get("translationGroupId") != question["translationGroupId"]:
            errors.append(
                f"{prefix}.translationGroupId does not match referenced lesson '{lesson_id}'."
            )

    if question["languageCode"] == "te":
        telugu_blob = " ".join(
            [
                question["topic"],
                question["question"],
                *options,
                question["correctAnswer"],
                question["explanation"],
            ]
        )
        if not TELUGU_UNICODE_RE.search(telugu_blob):
            errors.append(
                f"{prefix} is marked Telugu ('te') but contains no Telugu Unicode characters."
            )


def validate_quizzes_file(
    quizzes_path: Path = DEFAULT_QUIZZES_PATH,
    lessons_path: Path = DEFAULT_LESSONS_PATH,
):
    """Validate quizzes.json and return (is_valid, messages)."""
    errors = []
    if not quizzes_path.exists():
        return False, [f"Quizzes file not found: {quizzes_path}"]

    lesson_index, lesson_err = load_lesson_index(lessons_path)
    if lesson_err:
        return False, [lesson_err]

    try:
        raw_text = quizzes_path.read_text(encoding="utf-8")
    except OSError as exc:
        return False, [f"Failed to read {quizzes_path}: {exc}"]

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

    questions = data["questions"]
    if len(questions) < 20:
        errors.append(f"Expected at least 20 questions, found {len(questions)}.")

    for idx, question in enumerate(questions):
        validate_question(question, idx, lesson_index, errors)

    q_ids = [q.get("questionId") for q in questions if isinstance(q, dict)]
    if len(q_ids) != len(set(q_ids)):
        errors.append("Duplicate questionId values detected.")

    if questions and not errors:
        base_schema = schema_signature(questions[0])
        for idx, question in enumerate(questions[1:], start=1):
            if schema_signature(question) != base_schema:
                errors.append(f"questions[{idx}] schema does not match questions[0].")

        langs = {q["languageCode"] for q in questions}
        if langs != {"en", "te"}:
            errors.append(f"Expected both 'en' and 'te' questions, found {sorted(langs)}.")

    if errors:
        return False, errors

    difficulties = sorted({q["difficulty"] for q in questions})
    en_count = sum(1 for q in questions if q["languageCode"] == "en")
    te_count = sum(1 for q in questions if q["languageCode"] == "te")
    info = [
        f"[PASS] Validated {quizzes_path.name} ({len(questions)} questions, {len(raw_text.encode('utf-8'))} bytes).",
        f"[PASS] All {len(q_ids)} question IDs are unique and reference valid lessons in {lessons_path.name}.",
        f"[PASS] Languages: en ({en_count}), te ({te_count}) | Difficulties: {', '.join(difficulties)}.",
        "",
        "Quiz Validation Summary",
        "--------------------------------------------------",
        f"{'Metric':<28} {'Result'}",
        "--------------------------------------------------",
        f"{'Total Questions':<28} {len(questions)}",
        f"{'English (en)':<28} {en_count}",
        f"{'Telugu (te)':<28} {te_count}",
        f"{'Unique IDs & Lesson Refs':<28} PASS",
        f"{'Telugu Unicode (U+0C00-0C7F)':<28} PASS",
        "--------------------------------------------------",
    ]
    return True, info


def main():
    quizzes_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_QUIZZES_PATH
    lessons_arg = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_LESSONS_PATH
    ok, messages = validate_quizzes_file(quizzes_arg, lessons_arg)
    for msg in messages:
        prefix = "" if ok else "[FAIL] "
        print(f"{prefix}{msg}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
