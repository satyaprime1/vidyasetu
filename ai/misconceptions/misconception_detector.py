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
    {
        "id": "MISC-SOUND-VACUUM",
        "topic": "Sound",
        "triggers": ("sound travels in vacuum", "sound can travel through vacuum", "sound needs no medium"),
        "misunderstanding": "Assuming sound waves can travel through empty space like light.",
        "correct_concept": "Sound is a mechanical vibration and requires a medium (solid, liquid, or gas) to travel.",
        "example": "Astronauts in space cannot hear each other directly without radios because space is a vacuum.",
        "follow_up": "Does sound travel faster in steel or in air?",
    },
    {
        "id": "MISC-REFLECTION-ANGLE",
        "topic": "Reflection of Light",
        "triggers": ("angle of reflection is greater", "angle of incidence is not equal", "i != r"),
        "misunderstanding": "Thinking the angle of reflection differs from the angle of incidence on a smooth mirror.",
        "correct_concept": "By the Law of Reflection, the angle of incidence always equals the angle of reflection (i = r).",
        "example": "If light hits a plane mirror at 30 degrees to the normal, it reflects at 30 degrees.",
        "follow_up": "If the angle of incidence is 45 degrees, what is the angle of reflection?",
    },
    {
        "id": "MISC-LINEAR-SIGN",
        "topic": "Linear Equations",
        "triggers": ("keep same sign when transposing", "2x + 6 = 14 gives 2x = 20", "x = 10"),
        "misunderstanding": "Forgetting to flip '+' to '-' when moving a constant across the '=' sign.",
        "correct_concept": "When transposing a term across '=', its operation reverses (+ becomes -, - becomes +).",
        "example": "In 2x + 6 = 14, moving +6 to the right gives 2x = 14 - 6 = 8, so x = 4.",
        "follow_up": "What does x + 5 = 12 become when you move +5 to the right side?",
    },
    {
        "id": "MISC-AREA-PERIMETER",
        "topic": "Area and Perimeter",
        "triggers": ("area is 2(l+b)", "perimeter is l*b", "area = length + breadth"),
        "misunderstanding": "Swapping the formulas for area and perimeter of a rectangle.",
        "correct_concept": "Area measures inside surface (l x b), while Perimeter measures outer boundary (2 x (l + b)).",
        "example": "A 5 m by 3 m room has Area = 15 m^2 and Perimeter = 16 m.",
        "follow_up": "Which measurement tells you how much fencing is needed around a garden: area or perimeter?",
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
