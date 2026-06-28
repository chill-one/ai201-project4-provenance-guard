import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from provenance_guard.audit import write_audit_entry
from provenance_guard.certificates import (
    build_verified_human_badge,
    certificate_to_public,
)
from provenance_guard.db import (
    get_active_certificate,
    get_verification_request,
    insert_certificate,
    insert_verification_request,
    update_verification_request_status,
)
from provenance_guard.validation import normalize_text

certificates_bp = Blueprint("certificates", __name__)


@certificates_bp.post("/certificates/request")
def request_certificate():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    creator_id = normalize_text(body.get("creator_id"))
    verification_method = normalize_text(body.get("verification_method"))
    evidence = body.get("evidence", {})

    if not creator_id:
        return jsonify({"error": "creator_id is required."}), 400
    if not verification_method:
        return jsonify({"error": "verification_method is required."}), 400
    if evidence is None:
        evidence = {}
    if not isinstance(evidence, dict):
        return jsonify({"error": "evidence must be a JSON object when provided."}), 400

    timestamp = utc_now()
    request_id = str(uuid.uuid4())
    record = {
        "request_id": request_id,
        "creator_id": creator_id,
        "verification_method": verification_method,
        "evidence": evidence,
        "status": "pending_review",
        "timestamp": timestamp,
    }
    insert_verification_request(record)
    write_audit_entry(
        {
            "event_type": "certificate_requested",
            "content_id": request_id,
            "creator_id": creator_id,
            "timestamp": timestamp,
            "attribution": "certificate_request",
            "confidence": 0,
            "llm_score": 0,
            "status": "pending_review",
            "verification_request": record,
        }
    )

    return jsonify(record), 201


@certificates_bp.post("/certificates/<certificate_id>/approve")
def approve_certificate(certificate_id):
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    requested_certificate_id = normalize_text(certificate_id)
    request_id = normalize_text(body.get("request_id"))
    reviewer_notes = normalize_text(body.get("reviewer_notes") or body.get("notes"))

    verification_request = None
    if request_id:
        verification_request = get_verification_request(request_id)
    else:
        verification_request = get_verification_request(requested_certificate_id)

    if verification_request is None:
        return jsonify({"error": "verification request was not found."}), 404

    if request_id:
        final_certificate_id = requested_certificate_id
    else:
        request_id = verification_request["request_id"]
        final_certificate_id = f"cert-{uuid.uuid4()}"

    timestamp = utc_now()
    update_verification_request_status(request_id, "approved", timestamp)
    certificate = {
        "certificate_id": final_certificate_id,
        "creator_id": verification_request["creator_id"],
        "status": "active",
        "verification_method": verification_request["verification_method"],
        "evidence": verification_request["evidence"],
        "reviewer_notes": reviewer_notes,
        "issued_at": timestamp,
        "expires_at": body.get("expires_at"),
    }
    insert_certificate(certificate)
    public_certificate = certificate_to_public(certificate)
    badge = build_verified_human_badge(final_certificate_id)

    write_audit_entry(
        {
            "event_type": "certificate_approved",
            "content_id": final_certificate_id,
            "creator_id": certificate["creator_id"],
            "timestamp": timestamp,
            "attribution": "certificate_approved",
            "confidence": 0,
            "llm_score": 0,
            "status": "active",
            "request_id": request_id,
            "creator_certificate": public_certificate,
            "verified_human_badge": badge,
        }
    )

    return (
        jsonify(
            {
                "request_id": request_id,
                "creator_certificate": public_certificate,
                "verified_human_badge": badge,
            }
        ),
        201,
    )


@certificates_bp.get("/certificates/<creator_id>")
def get_certificate(creator_id):
    normalized_creator_id = normalize_text(creator_id)
    certificate = certificate_to_public(get_active_certificate(normalized_creator_id))
    badge = None
    if certificate:
        badge = build_verified_human_badge(certificate["certificate_id"])

    return jsonify(
        {
            "creator_id": normalized_creator_id,
            "creator_certificate": certificate,
            "verified_human_badge": badge,
            "status": "active" if certificate else "none",
        }
    )


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")
