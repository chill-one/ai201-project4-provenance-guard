import re

from provenance_guard.validation import clamp


def run_local_signal_fallback(text):
    words = re.findall(r"[A-Za-z']+", text.lower())
    word_count = len(words)
    unique_ratio = len(set(words)) / word_count if word_count else 0
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    sentence_lengths = [len(re.findall(r"[A-Za-z']+", s)) for s in sentences]
    avg_length = sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0
    length_variance = (
        sum((length - avg_length) ** 2 for length in sentence_lengths)
        / len(sentence_lengths)
        if sentence_lengths
        else 0
    )
    uniformity = 1 - clamp(length_variance / 100)

    lower = text.lower()
    generic_markers = [
        "in conclusion",
        "overall",
        "it is important to note",
        "furthermore",
        "transformative",
        "paradigm shift",
        "ethical implications",
        "responsible deployment",
        "stakeholders",
        "various sectors",
        "essential to consider",
        "serves as a reminder",
        "showcase",
        "underscores",
        "meaningful connection",
        "ever-changing",
        "on one side",
        "on the other",
        "studies show",
        "varies widely",
    ]
    formal_markers = [
        "extensively studied",
        "fundamental tension",
        "unintended consequences",
        "prolonged",
        "mandate",
    ]
    personal_markers = [
        " i ",
        " i've ",
        " my ",
        " we ",
        " our ",
        "friend",
        "remember",
        "yesterday",
    ]
    casual_markers = [
        "ok so",
        "honestly",
        "way too",
        "probably won't",
        "unless someone",
        "drags me",
        "underwhelming",
    ]

    generic_hits = sum(marker in lower for marker in generic_markers)
    formal_hits = sum(marker in lower for marker in formal_markers)
    personal_hits = sum(marker in f" {lower} " for marker in personal_markers)
    casual_hits = sum(marker in lower for marker in casual_markers)
    repetition_score = 1 - unique_ratio if word_count else 0

    llm_score = clamp(
        0.20
        + (0.65 * min(generic_hits / 5, 1))
        + (0.18 * min(formal_hits / 4, 1))
        + (0.10 * uniformity)
        + (0.05 * repetition_score)
        - (0.35 * min(personal_hits / 5, 1))
        - (0.25 * min(casual_hits / 4, 1))
    )
    confidence = min(max(llm_score, 1 - llm_score), 0.72)

    return {
        "ai_probability": round(llm_score, 4),
        "llm_score": round(llm_score, 4),
        "confidence": round(confidence, 4),
        "details": {
            "source": "local_fallback",
            "note": "Set GROQ_API_KEY to use the Groq LLM signal.",
            "word_count": word_count,
            "unique_word_ratio": round(unique_ratio, 4),
            "sentence_uniformity": round(uniformity, 4),
            "generic_marker_hits": generic_hits,
            "formal_marker_hits": formal_hits,
            "personal_marker_hits": personal_hits,
            "casual_marker_hits": casual_hits,
        },
    }
