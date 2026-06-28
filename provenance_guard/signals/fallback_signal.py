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
        "serves as a reminder",
        "showcase",
        "underscores",
        "meaningful connection",
        "ever-changing",
    ]
    personal_markers = [" i ", " my ", " we ", " our ", "remember", "yesterday"]

    generic_hits = sum(marker in lower for marker in generic_markers)
    personal_hits = sum(marker in f" {lower} " for marker in personal_markers)
    repetition_score = 1 - unique_ratio if word_count else 0

    llm_score = clamp(
        0.42
        + (0.20 * uniformity)
        + (0.18 * repetition_score)
        + (0.15 * min(generic_hits / 3, 1))
        - (0.15 * min(personal_hits / 3, 1))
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
            "personal_marker_hits": personal_hits,
        },
    }
