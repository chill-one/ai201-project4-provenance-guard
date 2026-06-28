import re
import statistics

from provenance_guard.validation import clamp


def run_stylometric_signal(text):
    words = words_from_text(text)
    sentences = sentence_lengths(text)
    word_count = len(words)

    if word_count < 20:
        return {
            "ai_probability": 0.5,
            "confidence": 0.5,
            "details": {
                "source": "stylometric_heuristics",
                "note": "Text is short, so structural statistics are weak.",
                "metrics": {"word_count": word_count},
            },
        }

    sentence_count = len(sentences)
    average_sentence_length = statistics.mean(sentences) if sentences else 0
    sentence_stddev = statistics.pstdev(sentences) if len(sentences) > 1 else 0
    sentence_uniformity = 1 - clamp(sentence_stddev / max(average_sentence_length, 1))
    type_token_ratio = len(set(words)) / word_count if word_count else 0
    repetition_ratio = 1 - type_token_ratio
    punctuation_chars = re.findall(r"[.!?,:;]", text)
    punctuation_density = len(punctuation_chars) / max(len(text), 1)
    punctuation_variety = len(set(punctuation_chars))

    vocabulary_score = clamp((0.68 - type_token_ratio) / 0.45)
    repetition_score = clamp((repetition_ratio - 0.24) / 0.36)
    punctuation_score = 1 - clamp(punctuation_variety / 5)

    ai_probability = clamp(
        (0.35 * sentence_uniformity)
        + (0.25 * vocabulary_score)
        + (0.20 * repetition_score)
        + (0.20 * punctuation_score)
    )
    confidence = clamp(0.5 + abs(ai_probability - 0.5) * 1.4, 0.5, 0.9)

    return {
        "ai_probability": round(ai_probability, 4),
        "confidence": round(confidence, 4),
        "details": {
            "source": "stylometric_heuristics",
            "metrics": {
                "word_count": word_count,
                "sentence_count": sentence_count,
                "average_sentence_length": round(average_sentence_length, 4),
                "sentence_length_stddev": round(sentence_stddev, 4),
                "sentence_uniformity": round(sentence_uniformity, 4),
                "type_token_ratio": round(type_token_ratio, 4),
                "repetition_ratio": round(repetition_ratio, 4),
                "punctuation_density": round(punctuation_density, 4),
                "punctuation_variety": punctuation_variety,
            },
            "weights": {
                "sentence_uniformity": 0.35,
                "vocabulary_diversity": 0.25,
                "repetition": 0.20,
                "punctuation_variety": 0.20,
            },
        },
    }


def words_from_text(text):
    return re.findall(r"[A-Za-z']+", text.lower())


def sentence_lengths(text):
    sentence_texts = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    lengths = [len(words_from_text(sentence)) for sentence in sentence_texts]
    return [length for length in lengths if length > 0]
