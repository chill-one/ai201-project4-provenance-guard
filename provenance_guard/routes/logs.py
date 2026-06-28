import json

from flask import Blueprint, jsonify, request

from provenance_guard.db import get_db

logs_bp = Blueprint("logs", __name__)


@logs_bp.get("/log")
def get_log():
    limit = request.args.get("limit", default=50, type=int)
    limit = max(1, min(limit, 200))

    rows = get_db().execute(
        """
        SELECT payload
        FROM audit_log
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    entries = [json.loads(row["payload"]) for row in rows]
    return jsonify({"entries": entries})
