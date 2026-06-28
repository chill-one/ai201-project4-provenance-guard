import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from provenance_guard.audit import write_audit_entry
from provenance_guard.db import (
    get_submission,
    insert_appeal,
    update_submission_status,
)
from provenance_guard.validation import normalize_text

appeals_bp = Blueprint("appeals", __name__)


@appeals_bp.post("/appeal")
@appeals_bp.post("/appeals")
def submit_appeal():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    content_id = normalize_text(body.get("content_id") or body.get("submission_id"))
    creator_reasoning = normalize_text(body.get("creator_reasoning") or body.get("reason"))

    if not content_id:
        return jsonify({"error": "content_id is required."}), 400
    if not creator_reasoning:
        return jsonify({"error": "creator_reasoning is required."}), 400

    submission = get_submission(content_id)
    if submission is None:
        return jsonify({"error": "content_id was not found."}), 404

    timestamp = utc_now()
    appeal_id = str(uuid.uuid4())
    update_submission_status(content_id, "under_review", timestamp)
    appeal = {
        "appeal_id": appeal_id,
        "content_id": content_id,
        "creator_reasoning": creator_reasoning,
        "status": "under_review",
        "timestamp": timestamp,
    }
    insert_appeal(appeal)

    original_payload = submission["payload"]
    entry = {
        "event_type": "appeal_submitted",
        "appeal_id": appeal_id,
        "content_id": content_id,
        "submission_id": content_id,
        "creator_id": submission["creator_id"],
        "timestamp": timestamp,
        "attribution": submission["attribution"],
        "confidence": submission["confidence"],
        "ai_probability": submission["ai_probability"],
        "llm_score": original_payload.get("llm_score", 0),
        "stylometry_score": original_payload.get("stylometry_score"),
        "lexical_pattern_score": original_payload.get("lexical_pattern_score"),
        "label": submission["label"],
        "status": "under_review",
        "appeal_filed": True,
        "appeal_reasoning": creator_reasoning,
        "original_classification": original_payload,
    }
    write_audit_entry(entry)

    return (
        jsonify(
            {
                "appeal_id": appeal_id,
                "content_id": content_id,
                "submission_id": content_id,
                "status": "under_review",
                "appeal_reasoning": creator_reasoning,
                "message": "Appeal received and content marked under review.",
                "original_classification": {
                    "attribution": submission["attribution"],
                    "confidence": submission["confidence"],
                    "ai_probability": submission["ai_probability"],
                    "label": submission["label"],
                },
            }
        ),
        201,
    )


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")
