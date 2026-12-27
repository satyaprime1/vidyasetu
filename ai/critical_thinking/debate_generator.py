"""Bilingual discussion and Socratic debate topic generator."""

from __future__ import annotations

from typing import Any

_DEBATE_TOPICS: dict[str, dict[str, Any]] = {
    "Electric Current": {
        "en_prompt": "Should lights in a home be connected in series or parallel? Defend your answer with evidence.",
        "te_prompt": "ఇంటిలోని బల్బులను సిరీస్‌లో కలపాలా లేదా సమాంతరంగా (parallel) కలపాలా? ఆధారాలతో వివరించండి.",
        "counterexample_hint": "Think about what happens to other bulbs if one bulb fuses in a series circuit.",
        "te_counterexample": "సిరీస్ వలయంలో ఒక బల్బు మాడిపోతే మిగిలిన బల్బులకు ఏమవుతుందో ఆలోచించండి.",
    },
    "Friction": {
        "en_prompt": "Is friction always a problem to be reduced, or is it essential in daily life? Give evidence.",
        "te_prompt": "ఘర్షణను ఎల్లప్పుడూ తగ్గించాలా, లేక నిత్యజీవితంలో అది అవసరమా? ఉదాహరణలతో చెప్పండి.",
        "counterexample_hint": "Consider walking on wet ice versus braking a bicycle.",
        "te_counterexample": "తడిగా ఉన్న మంచుపై నడవడం మరియు సైకిల్ బ్రేక్ వేయడం గురించి ఆలోచించండి.",
    },
}


def generate_discussion_prompt(
    topic: str,
    *,
    language: str = "en",
) -> dict[str, Any]:
    """Generate a Socratic discussion prompt for independent reasoning."""
    entry = _DEBATE_TOPICS.get(topic)
    is_te = language.lower() == "te"
    if entry is None:
        prompt = (
            f"{topic} పై మీ అభిప్రాయాన్ని ఒక శాస్త్రీయ ఆధారంతో వివరించండి."
            if is_te
            else f"State a claim about {topic} and support it with scientific evidence and an example."
        )
        counter = (
            f"{topic} లోని పరిస్థితి మారితే ఏమవుతుంది?"
            if is_te
            else f"What happens in {topic} if a key condition is reversed?"
        )
    else:
        prompt = entry["te_prompt"] if is_te else entry["en_prompt"]
        counter = entry["te_counterexample"] if is_te else entry["counterexample_hint"]

    return {
        "topic": topic,
        "language": language,
        "discussion_prompt": prompt,
        "counterexample_prompt": counter,
        "gemini_called": False,
        "source": "local_socratic_debate_generator",
    }
