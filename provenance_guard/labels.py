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
