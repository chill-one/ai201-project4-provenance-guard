from provenance_guard.validation import normalize_text


SUPPORTED_CONTENT_TYPES = {"text", "image_metadata"}


def normalize_submission_body(body):
    content_type = normalize_text(body.get("content_type")) or "text"
    if content_type not in SUPPORTED_CONTENT_TYPES:
        return None, f"content_type must be one of: {', '.join(sorted(SUPPORTED_CONTENT_TYPES))}."

    content = normalize_text(body.get("content") or body.get("text"))
    if not content:
        return None, "text or content is required."

    metadata = body.get("metadata", {})
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        return None, "metadata must be a JSON object when provided."

    detection_text = content
    if content_type == "image_metadata":
        detection_text = build_image_metadata_detection_text(content, metadata)

    return (
        {
            "content": content,
            "content_type": content_type,
            "metadata": metadata,
            "detection_text": detection_text,
        },
        None,
    )


def build_image_metadata_detection_text(content, metadata):
    metadata_lines = []
    for key in sorted(metadata):
        value = metadata[key]
        if isinstance(value, (str, int, float, bool)):
            metadata_lines.append(f"{key}: {value}")
        elif isinstance(value, list):
            simple_values = [str(item) for item in value if isinstance(item, (str, int, float))]
            if simple_values:
                metadata_lines.append(f"{key}: {', '.join(simple_values[:5])}")

    if not metadata_lines:
        return content
    return content + "\n" + "\n".join(metadata_lines[:8])
