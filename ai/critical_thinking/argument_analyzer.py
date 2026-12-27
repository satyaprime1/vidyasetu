"""Fair argument quality analyzer and Socratic questioning engine."""

from __future__ import annotations

from typing import Any

from ai.trust_engine.claim_checker import detect_unsupported_claims

_EVIDENCE_MARKERS = ("because", "since", "therefore", "evidence", "for example", "shows that", "ఎందుకంటే", "కాబట్టి", "ఉదాహరణకు")
_ALT_VIEW_MARKERS = ("however", "although", "on the other hand", "whereas", "while", "కానీ", "అయితే")


def evaluate_student_argument(
    *,
    topic: str,
    student_argument: str | None,
    reference_evidence: list[str] | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Evaluate reasoning quality fairly without scoring agreement with AI opinion."""
    text = (student_argument or "").strip()
    is_te = language.lower() == "te"
    if not text or len(text.split()) < 4:
        return {
            "status": "insufficient_evidence",
            "reasoning_score": None,
            "socratic_question": (
                f"{topic} గురించి మీ వాదనను మరియు దానికి గల కారణాన్ని వివరించగలరా?"
                if is_te
                else f"What is your main claim about {topic}, and what evidence supports it?"
            ),
        }

    lower = text.lower()
    claim_clear = len(text.split()) >= 5
    has_evidence = any(m in lower for m in _EVIDENCE_MARKERS)
    has_alt_view = any(m in lower for m in _ALT_VIEW_MARKERS)

    # Simple contradiction check
    contradiction = ("always increases" in lower and "always decreases" in lower)
    logical_consistent = not contradiction

    unsupported = []
    if reference_evidence:
        claim_res = detect_unsupported_claims(text, reference_evidence)
        unsupported = claim_res.get("unsupported_claims", [])

    score = 0.0
    if claim_clear:
        score += 1.5
    if has_evidence:
        score += 1.5
    if logical_consistent:
        score += 1.0
    if has_alt_view:
        score += 1.0
    if unsupported:
        score = max(1.0, score - 1.0)

    if not has_evidence:
        socratic_q = (
            "మీ వాదనకు మద్దతుగా ఒక ఉదాహరణ లేదా ఆధారాన్ని చెప్పగలరా?"
            if is_te
            else "What evidence or observation supports your claim?"
        )
    elif unsupported:
        socratic_q = (
            "మీరు చెప్పిన ఈ అంశాన్ని పాఠంలోని ఏ సూత్రంతో నిర్ధారిస్తారు?"
            if is_te
            else "Which principle from the lesson verifies that specific claim?"
        )
    elif not has_alt_view:
        socratic_q = (
            "దీనికి భిన్నమైన పరిస్థితిలో ఏమి జరుగుతుందో ఆలోచించగలరా?"
            if is_te
            else "Can you think of a counterexample or situation where the opposite might happen?"
        )
    else:
        socratic_q = (
            "చక్కని తర్కం! మీరు మీ వాదనను ఒక వాక్యంలో సంగ్రహించగలరా?"
            if is_te
            else "Strong reasoning! How would you summarize your conclusion in one sentence?"
        )

    return {
        "status": "evaluated",
        "topic": topic,
        "language": language,
        "reasoning_score": round(score, 1),
        "max_score": 5.0,
        "criteria": {
            "claim_clarity": claim_clear,
            "evidence_provided": has_evidence,
            "logical_consistency": logical_consistent,
            "alternative_viewpoint_recognized": has_alt_view,
        },
        "unsupported_claims": unsupported,
        "socratic_question": socratic_q,
        "opinion_neutral_scoring": True,
        "gemini_called": False,
    }
