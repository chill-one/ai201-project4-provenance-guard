import re

from provenance_guard.validation import clamp


PATTERN_FAMILIES = {
    "stock_transition": [
        "furthermore",
        "moreover",
        "in conclusion",
        "overall",
        "additionally",
    ],
    "generic_ai_phrasing": [
        "it is important to note",
        "transformative paradigm shift",
        "responsible deployment",
        "meaningful connection",
        "ethical implications",
        "numerous benefits",
    ],
    "template_framing": [
        "on one hand",
        "on the other hand",
        "on one side",
        "on the other",
        "serves as a reminder",
        "stakeholders across various sectors",
    ],
}

PERSONAL_OR_CASUAL_MARKERS = [
    "honestly",
    "my friend",
    "i finally",
    "i've been",
    "probably won't",
    "ok so",
    "underwhelming",
]


def run_lexical_pattern_signal(text):
    words = re.findall(r"[A-Za-z']+", text.lower())
    if len(words) < 20:
        return {
            "ai_probability": 0.5,
            "confidence": 0.5,
            "details": {
                "source": "lexical_patterns",
                "note": "Text is short, so phrase-pattern evidence is weak.",
                "matched_patterns": [],
                "pattern_count": 0,
                "casual_marker_count": 0,
            },
        }

    lower = text.lower()
    matched_patterns = []
    for family, patterns in PATTERN_FAMILIES.items():
        for pattern in patterns:
            if pattern in lower:
                matched_patterns.append({"family": family, "pattern": pattern})

    casual_marker_count = sum(marker in lower for marker in PERSONAL_OR_CASUAL_MARKERS)
    pattern_count = len(matched_patterns)
    ai_probability = clamp(
        0.18 + (pattern_count / 6) - (0.08 * min(casual_marker_count, 3))
    )
    confidence = clamp(0.5 + abs(ai_probability - 0.5), 0.5, 0.85)

    return {
        "ai_probability": round(ai_probability, 4),
        "confidence": round(confidence, 4),
        "details": {
            "source": "lexical_patterns",
            "matched_patterns": matched_patterns,
            "pattern_count": pattern_count,
            "casual_marker_count": casual_marker_count,
        },
    }
