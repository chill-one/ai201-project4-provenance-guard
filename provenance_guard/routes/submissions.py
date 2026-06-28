import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

from provenance_guard.audit import write_audit_entry
from provenance_guard.certificates import (
    build_verified_human_badge,
    certificate_to_public,
)
from provenance_guard.db import get_active_certificate, insert_submission
from provenance_guard.extensions import limiter
from provenance_guard.labels import build_transparency_label
from provenance_guard.modalities import normalize_submission_body
from provenance_guard.scoring import combine_signals
from provenance_guard.signals.groq_signal import run_llm_signal
from provenance_guard.signals.lexical_patterns import run_lexical_pattern_signal
from provenance_guard.signals.stylometry import run_stylometric_signal
from provenance_guard.validation import normalize_text

submissions_bp = Blueprint("submissions", __name__)


@submissions_bp.get("/")
def index():
    return jsonify(
        {
            "service": "Provenance Guard",
            "milestone": "Milestone 5 production layer with three-signal ensemble detection",
            "endpoints": {
                "submit": "POST /submit",
                "appeal": "POST /appeal",
                "appeals": "POST /appeals",
                "certificates_request": "POST /certificates/request",
                "certificates_lookup": "GET /certificates/<creator_id>",
                "dashboard": "GET /dashboard",
                "log": "GET /log",
                "ui": "GET /ui",
            },
        }
    )


@submissions_bp.post("/submit")
@limiter.limit("10 per minute;100 per day")
def submit():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    normalized_submission, validation_error = normalize_submission_body(body)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    text = normalized_submission["detection_text"]
    content_type = normalized_submission["content_type"]
    metadata = normalized_submission["metadata"]
    creator_id = normalize_text(body.get("creator_id"))
    title = normalize_text(body.get("title")) or "Untitled"

    if not creator_id:
        return jsonify({"error": "creator_id is required."}), 400

    groq_signal = run_llm_signal(text, current_app.config["GROQ_API_KEY"])
    stylometry_signal = run_stylometric_signal(text)
    lexical_pattern_signal = run_lexical_pattern_signal(text)
    classification = combine_signals(
        groq_signal, stylometry_signal, lexical_pattern_signal
    )
    content_id = str(uuid.uuid4())
    timestamp = utc_now()

    attribution = classification["result"]
    confidence = classification["confidence_score"]
    ai_probability = classification["ai_probability"]
    label = build_transparency_label(attribution, confidence)
    certificate = get_active_certificate(creator_id)
    creator_certificate = certificate_to_public(certificate)
    verified_human_badge = None
    if creator_certificate:
        verified_human_badge = build_verified_human_badge(
            creator_certificate["certificate_id"]
        )

    entry = {
        "event_type": "submission_classified",
        "content_id": content_id,
        "submission_id": content_id,
        "creator_id": creator_id,
        "title": title,
        "content_type": content_type,
        "metadata": metadata,
        "timestamp": timestamp,
        "attribution": attribution,
        "confidence": confidence,
        "ai_probability": ai_probability,
        "llm_score": groq_signal["llm_score"],
        "stylometry_score": stylometry_signal["ai_probability"],
        "lexical_pattern_score": lexical_pattern_signal["ai_probability"],
        "label": label,
        "status": "classified",
        "appeal_filed": False,
        "signals": {
            "groq_llm": groq_signal,
            "stylometry": stylometry_signal,
            "lexical_patterns": lexical_pattern_signal,
        },
        "scoring": {
            "weights": classification["weights"],
        },
        "ensemble": {
            "weights": classification["weights"],
            "signals": ["groq_llm", "stylometry", "lexical_patterns"],
        },
        "creator_certificate": creator_certificate,
        "verified_human_badge": verified_human_badge,
    }
    insert_submission(
        {
            "content_id": content_id,
            "creator_id": creator_id,
            "title": title,
            "content_type": content_type,
            "metadata": metadata,
            "attribution": attribution,
            "confidence": confidence,
            "ai_probability": ai_probability,
            "label": label,
            "status": "classified",
            "payload": entry,
            "timestamp": timestamp,
        }
    )
    write_audit_entry(entry)

    return (
        jsonify(
            {
                "content_id": content_id,
                "submission_id": content_id,
                "creator_id": creator_id,
                "title": title,
                "content_type": content_type,
                "metadata": metadata,
                "result": attribution,
                "attribution": attribution,
                "confidence": confidence,
                "confidence_score": confidence,
                "ai_probability": ai_probability,
                "label": label,
                "transparency_label": label,
                "signal_1": {
                    "name": "groq_llm",
                    "llm_score": groq_signal["llm_score"],
                    "ai_probability": groq_signal["ai_probability"],
                    "confidence": groq_signal["confidence"],
                    "details": groq_signal["details"],
                },
                "signal_2": {
                    "name": "stylometry",
                    "ai_probability": stylometry_signal["ai_probability"],
                    "confidence": stylometry_signal["confidence"],
                    "details": stylometry_signal["details"],
                },
                "signal_3": {
                    "name": "lexical_patterns",
                    "ai_probability": lexical_pattern_signal["ai_probability"],
                    "confidence": lexical_pattern_signal["confidence"],
                    "details": lexical_pattern_signal["details"],
                },
                "signals": {
                    "groq_llm": groq_signal,
                    "stylometry": stylometry_signal,
                    "lexical_patterns": lexical_pattern_signal,
                },
                "scoring": {
                    "weights": classification["weights"],
                },
                "ensemble": {
                    "weights": classification["weights"],
                    "signals": ["groq_llm", "stylometry", "lexical_patterns"],
                },
                "creator_certificate": creator_certificate,
                "verified_human_badge": verified_human_badge,
                "status": "classified",
            }
        ),
        201,
    )


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")
