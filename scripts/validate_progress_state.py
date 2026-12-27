"""Validate sample_data/progress_persistence_scenarios.json against lessons, quizzes, and invariants."""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCENARIOS_PATH = ROOT_DIR / "sample_data" / "progress_persistence_scenarios.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
METRICS_PATH = ROOT_DIR / "docs" / "progress-validation-metrics.json"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


def main():
    failures = []
    if not SCENARIOS_PATH.exists():
        print(f"[FAIL] Missing fixture file: {SCENARIOS_PATH}")
        sys.exit(1)

    try:
        doc = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
        lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        quizzes_doc = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"[FAIL] UTF-8 / JSON parse error: {exc}")
        sys.exit(1)

    valid_lesson_ids = {l["lessonId"] for l in lessons_doc["lessons"]}
    valid_question_ids = {q["questionId"] for q in quizzes_doc["questions"]}
    scenarios = doc.get("scenarios", {})

    if not doc.get("isIllustrativeFixture"):
        failures.append("isIllustrativeFixture must be true.")
    if len(scenarios) < 7:
        failures.append(f"Expected at least 7 progress scenarios, found {len(scenarios)}.")

    lesson_refs_checked = 0
    question_refs_checked = 0
    duplicate_event_ids_detected = []
    telugu_notes_verified = 0

    for name, sc in scenarios.items():
        # Check lessonId references
        if "lessonId" in sc:
            lesson_refs_checked += 1
            if sc["lessonId"] not in valid_lesson_ids:
                failures.append(f"Scenario '{name}' references unknown lessonId '{sc['lessonId']}'.")
        for lid in sc.get("completedLessonIds", []):
            lesson_refs_checked += 1
            if lid not in valid_lesson_ids:
                failures.append(f"Scenario '{name}' references unknown completed lessonId '{lid}'.")

        # Check questionIds references
        for qid in sc.get("questionIds", []):
            question_refs_checked += 1
            if qid not in valid_question_ids:
                failures.append(f"Scenario '{name}' references unknown questionId '{qid}'.")

        # Check progress percentage clamping (0..100)
        if "expectedProgressPercent" in sc:
            pct = sc["expectedProgressPercent"]
            if not isinstance(pct, (int, float)) or not (0.0 <= pct <= 100.0):
                failures.append(f"Scenario '{name}' expectedProgressPercent {pct} outside [0, 100].")

        # Check valid quiz scores (0 <= score <= maxScore)
        for att in sc.get("attempts", []):
            score = att.get("score")
            max_score = att.get("maxScore")
            if (
                not isinstance(score, int)
                or not isinstance(max_score, int)
                or max_score <= 0
                or not (0 <= score <= max_score)
            ):
                failures.append(f"Scenario '{name}' attempt {att.get('attemptId')} has invalid score {score}/{max_score}.")

        # Detect duplicate event_ids cleanly (expected in rapidDuplicateClicks)
        seen_events = set()
        for evt in sc.get("events", []):
            if "lesson_id" in evt:
                lesson_refs_checked += 1
                if evt["lesson_id"] not in valid_lesson_ids:
                    failures.append(f"Scenario '{name}' event references unknown lesson_id '{evt['lesson_id']}'.")
            eid = evt.get("event_id")
            if eid in seen_events:
                duplicate_event_ids_detected.append(eid)
            else:
                seen_events.add(eid)

        # Telugu Unicode integrity in Telugu note fixtures
        for note_key in ("draftNote", "noteText"):
            if note_key in sc:
                if TELUGU_UNICODE_RE.search(sc[note_key]):
                    telugu_notes_verified += 1
                else:
                    failures.append(f"Scenario '{name}.{note_key}' missing Telugu Unicode characters.")

    overall_pass = len(failures) == 0
    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "scenarioCount": len(scenarios),
        "lessonRefsChecked": lesson_refs_checked,
        "questionRefsChecked": question_refs_checked,
        "duplicateEventIdsDetected": len(duplicate_event_ids_detected),
        "teluguNotesVerified": telugu_notes_verified,
        "failures": failures,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    tag = "PASS" if overall_pass else "FAIL"
    print(
        f"[{tag}] Progress state validation: {len(scenarios)} scenarios, "
        f"{lesson_refs_checked} lesson refs, {question_refs_checked} quiz refs, "
        f"{len(duplicate_event_ids_detected)} duplicate event_ids caught, "
        f"{telugu_notes_verified} Telugu notes verified."
    )
    print(f"Metrics saved to: {METRICS_PATH.relative_to(ROOT_DIR)}")
    if failures:
        for f in failures:
            print(f"[FAIL] {f}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
