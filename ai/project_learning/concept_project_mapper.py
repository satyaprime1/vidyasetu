"""Concept-to-project intelligence grounded in Class 8 lessons with strict safety."""

from __future__ import annotations

from typing import Any

_SAFE_PROJECT_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "project_id": "proj_elec_led_circuit",
        "title": "Simple Low-Voltage LED Circuit",
        "telugu_title": "సాధారణ తక్కువ-వోల్టేజ్ LED వలయం",
        "telugu_summary": "3V బ్యాటరీ, స్విచ్ మరియు LED ఉపయోగించి విద్యుత్ వలయం ఎలా పనిచేస్తుందో పరిశీలించండి.",
        "lesson_id": "PHY_ELEC",
        "subject": "Science",
        "concepts": ["Electric Charge", "Electric Current", "Voltage"],
        "practical_applications": ["Torchlights", "Home indicator lights", "Battery-operated study lamps"],
        "objective": "Build a safe 3V closed circuit to observe current flow and switch control.",
        "learning_outcomes": [
            "Explain how a closed circuit allows electric current to flow.",
            "Identify the role of battery voltage and polarity in lighting an LED.",
        ],
        "required_components": ["3V coin cell or 2x AA battery", "LED", "220-ohm resistor", "copper wire", "paperclip switch"],
        "difficulty": "Beginner",
        "safety_precautions": [
            "Use ONLY 1.5V–3V battery cells; NEVER connect to wall/mains AC power.",
            "Include a resistor in series with the LED to prevent overheating.",
        ],
    },
    {
        "project_id": "proj_elec_conductivity_tester",
        "title": "Basic Electrical Conductivity Demonstration",
        "telugu_title": "విద్యుత్ వాహకత్వ పరీక్ష నమూనా",
        "telugu_summary": "బ్యాటరీ మరియు LED సహాయంతో ఏ పదార్థాలు విద్యుత్ వాహకాలో (conductors) మరియు అవాహకాలో (insulators) పరీక్షించండి.",
        "lesson_id": "PHY_ELEC",
        "subject": "Science",
        "concepts": ["Electric Current", "Resistance"],
        "practical_applications": ["Safe wire insulation", "Testing household materials", "Circuit troubleshooting"],
        "objective": "Classify everyday materials as conductors or insulators using a low-voltage tester.",
        "learning_outcomes": [
            "Distinguish conductors from insulators using observed LED brightness.",
            "Relate electrical resistance to current flow.",
        ],
        "required_components": ["3V battery", "LED", "220-ohm resistor", "connecting wires", "sample objects (coin, eraser, pencil lead)"],
        "difficulty": "Beginner",
        "safety_precautions": [
            "Use ONLY a 3V battery; never test wet hands or mains sockets.",
        ],
    },
    {
        "project_id": "proj_elec_night_light",
        "title": "Automatic Night-Light Model (LDR)",
        "telugu_title": "స్వయంచాలక నైట్-లైట్ నమూనా",
        "telugu_summary": "కాంతి తగ్గినప్పుడు LED వెలిగేలా తక్కువ వోల్టేజ్ సెన్సార్ వలయాన్ని నిర్మించండి.",
        "lesson_id": "PHY_ELEC",
        "subject": "Science",
        "concepts": ["Electric Current", "Voltage", "Resistance", "Reflection of Light"],
        "practical_applications": ["Automatic street lights", "Energy-saving corridor lamps"],
        "objective": "Demonstrate how a light-dependent resistor changes resistance with light to switch an LED.",
        "learning_outcomes": [
            "Explain how changing resistance controls circuit current and voltage division.",
        ],
        "required_components": ["9V battery", "LDR sensor", "NPN transistor", "LED", "resistors", "breadboard"],
        "difficulty": "Intermediate",
        "safety_precautions": [
            "Use ONLY a 9V DC battery; never connect to AC mains.",
            "Verify transistor pins before connecting the battery.",
        ],
    },
    {
        "project_id": "proj_friction_ramp",
        "title": "Surface Friction & Ramp Tester",
        "telugu_title": "ఘర్షణ మరియు వాలుతలం ప్రయోగం",
        "telugu_summary": "వివిధ ఉపరితలాలపై బొమ్మ కారు ఎంత దూరం వెళుతుందో కొలిచి ఘర్షణను అర్థం చేసుకోండి.",
        "lesson_id": "PHY_FORCE",
        "subject": "Science",
        "concepts": ["Friction", "Force and Pressure"],
        "practical_applications": ["Tire tread design", "Road safety", "Shoe sole grip"],
        "objective": "Measure how surface roughness affects sliding/rolling distance.",
        "learning_outcomes": [
            "Compare friction across cardboard, cloth, and smooth paper.",
        ],
        "required_components": ["cardboard ramp", "small toy car or marble", "cloth strip", "ruler"],
        "difficulty": "Beginner",
        "safety_precautions": ["Keep floor clear when rolling objects."],
    },
    {
        "project_id": "proj_bio_plant_light",
        "title": "Sunlight & Plant Growth Observation Log",
        "telugu_title": "సూర్యరశ్మి మరియు మొక్కల పెరుగుదల పరిశీలన",
        "telugu_summary": "సూర్యరశ్మి ఉన్న మరియు లేని ప్రదేశాలలో మొక్కల పెరుగుదలను పోల్చి కిరణజన్య సంయోగక్రియను అర్థం చేసుకోండి.",
        "lesson_id": "BIO_CELL",
        "subject": "Science",
        "concepts": ["Photosynthesis", "Cell Structure"],
        "practical_applications": ["Kitchen gardening", "Crop sunlight planning"],
        "objective": "Observe how sunlight availability impacts leaf colour and stem growth over 7 days.",
        "learning_outcomes": [
            "Connect sunlight exposure to photosynthesis and chlorophyll health.",
        ],
        "required_components": ["two small potted seedlings", "water", "ruler", "notebook"],
        "difficulty": "Beginner",
        "safety_precautions": ["Wash hands after handling soil."],
    },
)


_UNSAFE_PATTERNS = ("220v", "230v", "110v", "wall socket", "mains", "ac power", "high voltage")


def validate_project_safety(project: dict[str, Any]) -> dict[str, Any]:
    """Reject hazardous or mains-voltage project specifications."""
    text = " ".join([
        str(project.get("title") or ""),
        str(project.get("objective") or ""),
        " ".join(str(c) for c in project.get("required_components", [])),
    ]).lower()
    flagged = [pat for pat in _UNSAFE_PATTERNS if pat in text]
    return {
        "safe": len(flagged) == 0,
        "flagged_hazards": flagged,
        "reason": (
            f"Unsafe high-voltage/mains pattern detected: {', '.join(flagged)}."
            if flagged
            else "Low-voltage / classroom-safe."
        ),
    }


def map_concepts_to_projects(
    *,
    concepts: list[str] | None = None,
    lesson_id: str | None = None,
) -> list[dict[str, Any]]:
    """Map studied concepts or lesson_id to safe, lesson-grounded practical projects."""
    target_concepts = {c.strip().lower() for c in (concepts or []) if c and c.strip()}
    target_lesson = (lesson_id or "").strip().lower()

    matched: list[dict[str, Any]] = []
    for proj in _SAFE_PROJECT_CATALOG:
        proj_concepts = {c.lower() for c in proj["concepts"]}
        lesson_match = bool(target_lesson and proj["lesson_id"].lower() == target_lesson)
        concept_match = bool(target_concepts and (proj_concepts & target_concepts))
        if (not target_concepts and not target_lesson) or lesson_match or concept_match:
            matched.append(dict(proj))
    return matched
