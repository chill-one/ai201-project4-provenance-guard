import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request

from provenance_guard.audit import write_audit_entry
from provenance_guard.labels import build_preliminary_label
from provenance_guard.signals.groq_signal import run_llm_signal
from provenance_guard.validation import normalize_text

submissions_bp = Blueprint("submissions", __name__)


@submissions_bp.get("/")
def index():
    return jsonify(
        {
            "service": "Provenance Guard",
            "milestone": "M3 submission endpoint + first detection signal",
            "endpoints": {
                "submit": "POST /submit",
                "log": "GET /log",
            },
        }
    )


@submissions_bp.post("/submit")
def submit():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    text = normalize_text(body.get("text") or body.get("content"))
    creator_id = normalize_text(body.get("creator_id"))
    title = normalize_text(body.get("title")) or "Untitled"

    if not text:
        return jsonify({"error": "text is required."}), 400
    if not creator_id:
        return jsonify({"error": "creator_id is required."}), 400

    signal = run_llm_signal(text, current_app.config["GROQ_API_KEY"])
    content_id = str(uuid.uuid4())
    timestamp = utc_now()

    attribution = attribution_from_score(signal["llm_score"])
    confidence = signal["confidence"]
    label = build_preliminary_label(attribution, confidence)

    entry = {
        "content_id": content_id,
        "submission_id": content_id,
        "creator_id": creator_id,
        "timestamp": timestamp,
        "attribution": attribution,
        "confidence": confidence,
        "llm_score": signal["llm_score"],
        "label": label,
        "status": "classified",
        "signal": {
            "name": "groq_llm",
            "details": signal["details"],
        },
    }
    write_audit_entry(entry)

    return (
        jsonify(
            {
                "content_id": content_id,
                "submission_id": content_id,
                "creator_id": creator_id,
                "title": title,
                "attribution": attribution,
                "confidence": confidence,
                "label": label,
                "signal_1": {
                    "name": "groq_llm",
                    "llm_score": signal["llm_score"],
                    "confidence": signal["confidence"],
                    "details": signal["details"],
                },
                "status": "classified",
            }
        ),
        201,
    )


def attribution_from_score(llm_score):
    if llm_score >= 0.75:
        return "likely_ai"
    if llm_score <= 0.30:
        return "likely_human"
    return "uncertain"


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")
