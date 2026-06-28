from provenance_guard.validation import clamp

ENSEMBLE_SIGNAL_WEIGHTS = {
    "groq_llm": 0.50,
    "stylometry": 0.30,
    "lexical_patterns": 0.20,
}


def combine_signals(groq_signal, stylometry_signal, lexical_pattern_signal):
    groq_probability = groq_signal["ai_probability"]
    stylometry_probability = stylometry_signal["ai_probability"]
    lexical_probability = lexical_pattern_signal["ai_probability"]
    ai_probability = clamp(
        (ENSEMBLE_SIGNAL_WEIGHTS["groq_llm"] * groq_probability)
        + (ENSEMBLE_SIGNAL_WEIGHTS["stylometry"] * stylometry_probability)
        + (ENSEMBLE_SIGNAL_WEIGHTS["lexical_patterns"] * lexical_probability)
    )
    confidence_score = max(ai_probability, 1 - ai_probability)
    result = result_from_probability(ai_probability)

    return {
        "result": result,
        "ai_probability": round(ai_probability, 4),
        "confidence_score": round(confidence_score, 4),
        "weights": ENSEMBLE_SIGNAL_WEIGHTS,
    }


def result_from_probability(ai_probability):
    if ai_probability >= 0.85:
        return "likely_ai"
    if ai_probability <= 0.25:
        return "likely_human"
    return "uncertain"
