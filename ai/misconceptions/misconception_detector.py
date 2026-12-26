"""Class 8 Science & Mathematics misconception detector."""

from __future__ import annotations

from typing import Any

from ai.misconceptions.error_pattern_analyzer import analyze_error_patterns

KNOWN_MISCONCEPTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "MISC-CELL-WALL",
        "topic": "Cell Structure",
        "triggers": ("animal cell has cell wall", "cell wall in animal", "animal cells have cell walls"),
        "misunderstanding": "Thinking animal cells have a rigid cell wall like plant cells.",
        "correct_concept": "Only plant cells (and fungi/bacteria) have a cell wall; animal cells only have a flexible cell membrane.",
        "example": "Plant stems stand upright because of rigid cell walls, while animal skin is flexible.",
        "follow_up": "Which outer layer gives plants their rigid shape?",
    },
    {
        "id": "MISC-PRESSURE-MULT",
        "topic": "Force and Pressure",
        "triggers": ("pressure = force * area", "force x area", "force multiplied by area", "80 pa"),
        "misunderstanding": "Multiplying Force by Area instead of dividing Force by Area.",
        "correct_concept": "Pressure is Force divided by Area (P = F / A). Smaller area produces greater pressure.",
        "example": "A sharp knife cuts easily because the same force acts on a tiny area, creating high pressure.",
        "follow_up": "If the area decreases while force stays the same, does pressure increase or decrease?",
    },
    {
        "id": "MISC-FRAC-DENOM",
        "topic": "Fractions",
        "triggers": ("add denominators", "adding denominators", "1/2 + 1/3 = 2/5"),
        "misunderstanding": "Adding numerators and denominators directly when adding unlike fractions.",
        "correct_concept": "Convert fractions to a common denominator (equivalent fractions) before adding numerators.",
        "example": "1/2 + 1/4 = 2/4 + 1/4 = 3/4, not 2/6.",
        "follow_up": "What common denominator would you use to add 1/2 and 1/3?",
    },
    {
        "id": "MISC-PHOTO-CO2",
        "topic": "Photosynthesis",
        "triggers": ("release carbon dioxide during photosynthesis", "plants release co2 in photosynthesis"),
        "misunderstanding": "Confusing photosynthesis gas release with respiration.",
        "correct_concept": "During photosynthesis, green plants take in CO2 and release Oxygen (O2).",
        "example": "Aquatic plants release oxygen bubbles when kept in sunlight.",
        "follow_up": "Which gas do plants absorb from air during photosynthesis?",
    },
)


def detect_misconceptions(
    *,
    student_text: str | None = None,
    incorrect_attempts: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Detect known misconceptions from student reasoning or repeated incorrect answers."""

    patterns = analyze_error_patterns(incorrect_attempts)
    combined_texts: list[tuple[str, str]] = []
    if student_text and student_text.strip():
        combined_texts.append((student_text.strip().lower(), "possible_misunderstanding"))

    for att in incorrect_attempts or []:
        if not isinstance(att, dict):
            continue
        topic = str(att.get("topic") or "").strip()
        ans = str(att.get("selected_answer") or "").strip()
        reason = str(att.get("student_reasoning") or "").strip()
        blob = f"{ans} {reason}".strip().lower()
        if blob:
            cls = patterns.get(topic, {}).get("classification", "isolated_slip")
            conf = "confirmed_pattern" if cls == "confirmed_pattern" else "possible_misunderstanding"
            combined_texts.append((blob, conf))

    detected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for blob, confidence in combined_texts:
        for rule in KNOWN_MISCONCEPTIONS:
            if rule["id"] in seen_ids:
                continue
            if any(trig in blob for trig in rule["triggers"]):
                seen_ids.add(rule["id"])
                detected.append(
                    {
                        "misconception_id": rule["id"],
                        "topic": rule["topic"],
                        "confidence": confidence,
                        "misunderstanding": rule["misunderstanding"],
                        "correct_concept": rule["correct_concept"],
                        "example": rule["example"],
                        "follow_up_question": rule["follow_up"],
                        "recommended_practice": f"Practice 3 concept questions on {rule['topic']}.",
                    }
                )

    return detected
