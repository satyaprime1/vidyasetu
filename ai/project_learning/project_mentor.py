"""Progress-aware bilingual (Telugu/English) offline-first AI project mentor."""

from __future__ import annotations

from typing import Any

from ai.project_learning.concept_project_mapper import _SAFE_PROJECT_CATALOG

_TROUBLESHOOTING_RULES: tuple[dict[str, Any], ...] = (
    {
        "keywords": ("led", "not glowing", "not lighting", "not working", "వెలగడం లేదు"),
        "diagnosis": "LED polarity may be reversed, or the circuit may be open.",
        "en_guidance": (
            "Check 3 things safely: (1) Long leg (+) of the LED goes to battery (+), "
            "(2) All wire/switch contacts are tight with no gap, and "
            "(3) The battery is not drained."
        ),
        "te_guidance": (
            "ఈ 3 విషయాలు తనిఖీ చేయండి: (1) LED పొడవైన కాలు (+) బ్యాటరీ (+) కు కలపాలి, "
            "(2) వలయంలో ఎక్కడా తెరుచుకున్న (open) భాగం లేకుండా వైర్లు గట్టిగా కలపాలి, "
            "(3) బ్యాటరీ చార్జ్ ఉందో లేదో చూడండి."
        ),
    },
    {
        "keywords": ("switch", "missing", "unavailable", "స్విచ్ లేదు"),
        "diagnosis": "Standard toggle switch is unavailable.",
        "en_guidance": "Use a paperclip and two thumbtacks on cardboard as a safe homemade switch.",
        "te_guidance": "స్విచ్ లేకపోతే, కార్డ్‌బోర్డ్‌పై పేపర్‌క్లిప్ మరియు రెండు పిన్నులతో సులభమైన స్విచ్ తయారు చేయవచ్చు.",
    },
    {
        "keywords": ("hot", "heat", "resistor", "వేడి"),
        "diagnosis": "Missing series resistor causing excess current.",
        "en_guidance": "Disconnect the battery immediately and add a 220-ohm resistor in series with the LED.",
        "te_guidance": "వెంటనే బ్యాటరీ తీసివేసి, LED తో సిరీస్‌లో 220-ఓమ్ నిరోధకాన్ని (resistor) కలపండి.",
    },
)


def guide_project_stage(
    project_id: str,
    *,
    stage_id: str = "understand_problem",
    language: str = "en",
    offline_mode: bool = True,
) -> dict[str, Any]:
    """Provide stage-aware mentoring in Telugu or English without calling Gemini offline."""
    proj = next((p for p in _SAFE_PROJECT_CATALOG if p["project_id"] == project_id), None)
    if proj is None:
        return {"ok": False, "error": f"Unknown project_id '{project_id}'."}

    lang = language.lower()
    if lang == "te":
        message = (
            f"ప్రాజెక్ట్: {proj['telugu_title']} (దశ: {stage_id}). "
            f"{proj['telugu_summary']} భద్రత: {proj['safety_precautions'][0]}"
        )
    else:
        message = (
            f"Project: {proj['title']} (Stage: {stage_id}). "
            f"Focus on: {proj['objective']} Safety: {proj['safety_precautions'][0]}"
        )

    return {
        "ok": True,
        "project_id": project_id,
        "stage_id": stage_id,
        "language": lang,
        "offline_mode": offline_mode,
        "gemini_called": False,
        "source": "local_project_mentor",
        "guidance": message,
        "follow_up_question": (
            "మీరు ఈ దశలో ఏమి గమనించారో మీ సొంత మాటల్లో చెప్పగలరా?"
            if lang == "te"
            else "Can you explain in your own words what you expect to observe in this stage?"
        ),
    }


def troubleshoot_project_issue(
    issue_description: str,
    *,
    language: str = "en",
    offline_mode: bool = True,
) -> dict[str, Any]:
    """Provide deterministic troubleshooting guidance in Telugu or English."""
    lower = (issue_description or "").lower()
    lang = language.lower()

    for rule in _TROUBLESHOOTING_RULES:
        if any(kw in lower for kw in rule["keywords"]):
            return {
                "matched": True,
                "diagnosis": rule["diagnosis"],
                "guidance": rule["te_guidance"] if lang == "te" else rule["en_guidance"],
                "language": lang,
                "offline_mode": offline_mode,
                "gemini_called": False,
                "source": "local_project_troubleshooter",
            }

    return {
        "matched": False,
        "diagnosis": "Specific issue not found in offline troubleshooting guide.",
        "guidance": (
            "దయచేసి కనెక్షన్లు, బ్యాటరీ వోల్టేజ్ మరియు భద్రతా నియమాలను తనిఖీ చేయండి. కొత్త సమస్యల కోసం ఇంటర్నెట్ అవసరం."
            if lang == "te"
            else "Check all connections, battery polarity, and safety rules. Internet access is needed for live AI troubleshooting."
        ),
        "language": lang,
        "offline_mode": offline_mode,
        "gemini_called": False,
        "source": "local_project_troubleshooter",
    }
