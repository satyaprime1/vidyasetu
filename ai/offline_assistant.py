"""Offline learning assistance using downloaded lessons, predefined summaries, and rules.

This module NEVER calls the Gemini API and NEVER presents offline results as
generative AI.
"""

from __future__ import annotations

import re
from typing import Any

# Curated Class 8 Telugu & English baseline explanations for offline availability.
PREDEFINED_EXPLANATIONS: tuple[dict[str, Any], ...] = (
    {
        "keywords": ("cell", "కణం", "cell structure", "కణ నిర్మాణం"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] కణం (Cell) అనేది అన్ని జీవుల యొక్క ప్రాథమిక నిర్మాణాత్మక మరియు "
            "క్రియాత్మక ప్రమాణం. మొక్క కణానికి కణ గోడ (Cell Wall) మరియు హరితరేణువులు (Chloroplasts) ఉంటాయి, "
            "కానీ జంతు కణానికి ఇవి ఉండవు."
        ),
        "en": (
            "[Offline Study Summary] A cell is the basic structural and functional unit of all living organisms. "
            "Plant cells have a cell wall and chloroplasts, whereas animal cells do not."
        ),
    },
    {
        "keywords": ("photosynthesis", "కిరణజన్య", "కిరణజన్య సంయోగక్రియ"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] కిరణజన్య సంయోగక్రియ (Photosynthesis) అంటే మొక్కలు సూర్యకాంతి, "
            "నీరు మరియు కార్బన్ డయాక్సైడ్ సహాయంతో ఆకుపచ్చ పత్రహరితం (Chlorophyll) ద్వారా తమ ఆహారాన్ని "
            "తయారు చేసుకునే ప్రక్రియ."
        ),
        "en": (
            "[Offline Study Summary] Photosynthesis is the process by which green plants use sunlight, water, "
            "and carbon dioxide with chlorophyll to prepare their own food and release oxygen."
        ),
    },
    {
        "keywords": ("force", "pressure", "బలం", "పీడనం"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] బలం (Force) అనేది ఒక వస్తువును నెట్టడం లేదా లాగడం. "
            "ఒక యూనిట్ వైశాల్యంపై పనిచేసే బలాన్ని పీడనం (Pressure = Force / Area) అంటారు."
        ),
        "en": (
            "[Offline Study Summary] Force is a push or a pull acting on an object. "
            "Pressure is the force acting per unit area (Pressure = Force / Area)."
        ),
    },
    {
        "keywords": ("friction", "ఘర్షణ"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] ఘర్షణ (Friction) అనేది రెండు స్పర్శిస్తున్న ఉపరితలాల మధ్య కదలికను "
            "వ్యతిరేకించే బలం. ఇది మనం నడవడానికి మరియు వస్తువులను పట్టుకోవడానికి సహాయపడుతుంది."
        ),
        "en": (
            "[Offline Study Summary] Friction is a contact force that opposes the relative motion between "
            "two surfaces in contact. It helps us walk and hold objects."
        ),
    },
    {
        "keywords": ("sound", "vibration", "ధ్వని", "కంపనం"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] ధ్వని (Sound) కంపించే వస్తువుల ద్వారా ఉత్పత్తి అవుతుంది. "
            "ధ్వని ప్రయాణించడానికి గాలి, నీరు లేదా ఘనపదార్థం వంటి యానకం (Medium) అవసరం; శూన్యంలో ధ్వని ప్రయాణించదు."
        ),
        "en": (
            "[Offline Study Summary] Sound is produced by vibrating objects and needs a medium "
            "(solid, liquid, or gas) to travel. Sound cannot travel through a vacuum."
        ),
    },
    {
        "keywords": ("light", "reflection", "కాంతి", "పరావర్తనం"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] కాంతి ఒక నునుపైన ఉపరితలంపై పడి తిరిగి వెనక్కి రావడాన్ని కాంతి పరావర్తనం "
            "(Reflection of Light) అంటారు. పతన కోణం (Angle of Incidence) పరావర్తన కోణానికి (Angle of Reflection) సమానం."
        ),
        "en": (
            "[Offline Study Summary] Reflection of light is the bouncing back of light from a smooth surface. "
            "The angle of incidence is always equal to the angle of reflection."
        ),
    },
    {
        "keywords": ("metal", "metals", "non-metal", "malleability", "లోహం", "లోహాలు", "అలోహాలు"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] లోహాలు (Metals) సాధారణంగా గట్టిగా, మెరిసేవిగా ఉంటాయి మరియు వేడిని, "
            "విద్యుత్తును బాగా ప్రసరింపజేస్తాయి. లోహాలను పలుచని రేకులుగా కొట్టగల ధర్మాన్ని సంఘాతవర్ధనీయత (Malleability) అంటారు."
        ),
        "en": (
            "[Offline Study Summary] Metals are generally hard, lustrous, and good conductors of heat and electricity. "
            "The property by which metals can be beaten into thin sheets is called malleability."
        ),
    },
    {
        "keywords": ("microorganism", "microorganisms", "bacteria", "సూక్ష్మజీవులు", "బ్యాక్టీరియా"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] కంటికి నేరుగా కనిపించని అతి చిన్న జీవులను సూక్ష్మజీవులు (Microorganisms) అంటారు. "
            "వీటిలో బ్యాక్టీరియా, శిలీంధ్రాలు, ప్రోటోజోవా మరియు ఆల్గే ఉంటాయి."
        ),
        "en": (
            "[Offline Study Summary] Microorganisms are tiny living organisms too small to be seen with the naked eye. "
            "Major groups include bacteria, fungi, protozoa, and algae."
        ),
    },
    {
        "keywords": ("combustion", "flame", "fuel", "దహనం", "జ్వాల"),
        "te": (
            "[ఆఫ్‌లైన్ పాఠ్య సారాంశం] ఒక పదార్థం ఆక్సిజన్‌తో చర్య జరిపి వేడిని మరియు కాంతిని విడుదల చేసే ప్రక్రియను "
            "దహనం (Combustion) అంటారు. దహనానికి ఇంధనం, ఆక్సిజన్ మరియు జ్వలన ఉష్ణోగ్రత అవసరం."
        ),
        "en": (
            "[Offline Study Summary] Combustion is a chemical process in which a substance reacts with oxygen "
            "to give off heat and light. Fuel, oxygen, and ignition temperature are required."
        ),
    },
)

RULE_BASED_GUIDES: tuple[dict[str, Any], ...] = (
    {
        "keywords": ("speed", "distance", "time", "వేగం", "దూరం"),
        "response_types": ("step_by_step", "explanation", "revision_notes"),
        "te": (
            "[ఆఫ్‌లైన్ నియమ ఆధారిత సూచన]\n"
            "1. సూత్రం: వేగం (Speed) = దూరం (Distance) / కాలం (Time).\n"
            "2. ముందుగా ఇచ్చిన దూరం మరియు కాలాన్ని ఒకే ప్రమాణాల్లో (ఉదా: మీటర్లు, సెకన్లు) రాయండి.\n"
            "3. దూరాన్ని కాలంతో భాగించి వేగాన్ని కనుగొనండి."
        ),
        "en": (
            "[Offline Rule-Based Guide]\n"
            "1. Formula: Speed = Distance / Time.\n"
            "2. Convert distance and time into matching units (e.g., meters and seconds).\n"
            "3. Divide Distance by Time to find Speed."
        ),
    },
    {
        "keywords": ("percentage", "percent", "శాతం"),
        "response_types": ("step_by_step", "explanation"),
        "te": (
            "[ఆఫ్‌లైన్ నియమ ఆధారిత సూచన]\n"
            "1. భాగం మరియు మొత్తం విలువలను గుర్తించండి.\n"
            "2. సూత్రం: శాతం (%) = (భాగం / మొత్తం) × 100.\n"
            "3. గుణకారం చేసి చివరగా % గుర్తు పెట్టండి."
        ),
        "en": (
            "[Offline Rule-Based Guide]\n"
            "1. Identify the part value and the total value.\n"
            "2. Formula: Percentage (%) = (Part / Total) x 100.\n"
            "3. Multiply and write the result with the % symbol."
        ),
    },
    {
        "keywords": ("linear equation", "equation", "solve for x", "సమీకరణం"),
        "response_types": ("step_by_step", "explanation"),
        "te": (
            "[ఆఫ్‌లైన్ నియమ ఆధారిత సూచన]\n"
            "1. చరరాశి (x) ఉన్న పదాలను ఒక వైపుకు, స్థిర సంఖ్యలను మరొక వైపుకు తీసుకురండి.\n"
            "2. వైపు మార్చినప్పుడు + గుర్తు - గా, - గుర్తు + గా మారుతుంది.\n"
            "3. చివరగా x గుణకంతో భాగించి x విలువను కనుగొనండి."
        ),
        "en": (
            "[Offline Rule-Based Guide]\n"
            "1. Move variable terms (e.g., x) to one side and constant numbers to the other side.\n"
            "2. Flip signs when transposing across '=' (+ becomes -, x becomes /).\n"
            "3. Divide both sides by the coefficient of x to find the solution."
        ),
    },
    {
        "keywords": ("area", "perimeter", "rectangle", "వైశాల్యం", "చుట్టుకొలత"),
        "response_types": ("step_by_step", "explanation", "revision_notes"),
        "te": (
            "[ఆఫ్‌లైన్ నియమ ఆధారిత సూచన]\n"
            "1. దీర్ఘచతురస్ర వైశాల్యం (Area) = పొడవు × వెడల్పు (l × b).\n"
            "2. దీర్ఘచతురస్ర చుట్టుకొలత (Perimeter) = 2 × (పొడవు + వెడల్పు).\n"
            "3. విలువలను ఒకే యూనిట్లలో (cm లేదా m) ఉంచి లెక్కించండి."
        ),
        "en": (
            "[Offline Rule-Based Guide]\n"
            "1. Area of a rectangle = length x breadth (l x b).\n"
            "2. Perimeter of a rectangle = 2 x (length + breadth).\n"
            "3. Ensure both dimensions use the same unit before multiplying or adding."
        ),
    },
)


def _select_language_text(entry: dict[str, Any], language: str) -> str:
    if language == "en":
        return entry["en"]
    if language == "bilingual":
        return f"{entry['te']}\n\n{entry['en']}"
    return entry["te"]


def _tokenize(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[\w\u0C00-\u0C7F]+", (text or "").lower()) if len(tok) >= 2}


def find_predefined_explanation(question: str, language: str = "te") -> str | None:
    """Match a question against curated offline Class 8 explanations."""

    q_lower = (question or "").strip().lower()
    if not q_lower:
        return None

    for entry in PREDEFINED_EXPLANATIONS:
        if any(kw in q_lower for kw in entry["keywords"]):
            return _select_language_text(entry, language)
    return None


def rule_based_offline_help(
    question: str,
    language: str = "te",
    response_type: str = "step_by_step",
) -> str | None:
    """Provide rule-based Class 8 study/problem-solving steps offline."""

    q_lower = (question or "").strip().lower()
    if not q_lower:
        return None

    for guide in RULE_BASED_GUIDES:
        if response_type in guide["response_types"] and any(kw in q_lower for kw in guide["keywords"]):
            return _select_language_text(guide, language)
    return None


def search_downloaded_lessons(
    question: str,
    downloaded_lessons: list[dict[str, Any]] | None,
    language: str = "te",
) -> str | None:
    """Search locally downloaded lesson dictionaries for relevant offline content."""

    if not downloaded_lessons:
        return None

    q_tokens = _tokenize(question)
    if not q_tokens:
        return None

    best_score = 0
    best_snippet: str | None = None

    for lesson in downloaded_lessons:
        title = str(lesson.get("title_te") or lesson.get("title") or "").strip()
        summary = str(lesson.get("summary") or "").strip()
        sections = lesson.get("content", {}).get("sections", []) if isinstance(lesson.get("content"), dict) else []

        lesson_text = f"{title} {lesson.get('title', '')} {summary}"
        lesson_overlap = len(q_tokens & _tokenize(lesson_text))
        if lesson_overlap > best_score and summary:
            best_score = lesson_overlap
            best_snippet = f"[From Downloaded Lesson: {title or 'Lesson'}]\n{summary}"

        for sec in sections:
            if not isinstance(sec, dict):
                continue
            heading_te = str(sec.get("heading_te") or "")
            heading_en = str(sec.get("heading_en") or "")
            body_te = str(sec.get("body_te") or "")
            body_en = str(sec.get("body_en") or "")
            sec_text = f"{heading_te} {heading_en} {body_te} {body_en}"
            overlap = len(q_tokens & _tokenize(sec_text))
            if overlap > best_score:
                best_score = overlap
                if language == "en":
                    chosen_heading = heading_en or heading_te or title
                    chosen_body = body_en or body_te
                elif language == "bilingual":
                    chosen_heading = f"{heading_te} / {heading_en}".strip(" /")
                    chosen_body = f"{body_te}\n{body_en}".strip()
                else:
                    chosen_heading = heading_te or heading_en or title
                    chosen_body = body_te or body_en
                if chosen_body:
                    best_snippet = f"[From Downloaded Lesson: {chosen_heading}]\n{chosen_body}"

    return best_snippet if best_score > 0 else None
