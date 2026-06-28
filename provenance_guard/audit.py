import json

from provenance_guard.db import get_db


def write_audit_entry(entry):
    db = get_db()
    db.execute(
        """
        INSERT INTO audit_log (
            content_id, creator_id, attribution, confidence, llm_score,
            status, payload, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            entry["content_id"],
            entry.get("creator_id", "unknown"),
            entry.get("attribution", "unknown"),
            entry.get("confidence", 0),
            entry.get("llm_score", 0),
            entry["status"],
            json.dumps(entry, sort_keys=True),
            entry["timestamp"],
        ),
    )
    db.commit()
