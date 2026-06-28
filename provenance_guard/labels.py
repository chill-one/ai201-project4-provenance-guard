LABEL_TEMPLATES = {
    "likely_ai": (
        "Provenance Guard: This work is likely AI-generated. "
        "The detection score is {confidence_percent}% confidence. "
        "The creator may appeal this label."
    ),
    "likely_human": (
        "Provenance Guard: This work is likely human-created. "
        "The detection score is {confidence_percent}% confidence."
    ),
    "uncertain": (
        "Provenance Guard: Authorship is uncertain. The detection signals were "
        "mixed or not strong enough, with {confidence_percent}% confidence. "
        "This should not be treated as an AI-generated label."
    ),
}


def build_transparency_label(result, confidence_score):
    confidence_percent = round(confidence_score * 100)
    return LABEL_TEMPLATES[result].format(confidence_percent=confidence_percent)


def build_preliminary_label(attribution, confidence):
    confidence_percent = round(confidence * 100)
    if attribution == "likely_ai":
        return (
            "Preliminary Provenance Guard label: This work may be AI-generated. "
            f"Signal 1 is {confidence_percent}% confident. More signals will be "
            "added before final classification."
        )
    if attribution == "likely_human":
        return (
            "Preliminary Provenance Guard label: This work appears human-created. "
            f"Signal 1 is {confidence_percent}% confident. More signals will be "
            "added before final classification."
        )
    return (
        "Preliminary Provenance Guard label: Authorship is uncertain from the "
        f"first signal alone. Signal 1 is {confidence_percent}% confident."
    )
