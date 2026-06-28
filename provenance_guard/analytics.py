import json

from provenance_guard.certificates import build_verified_human_badge
from provenance_guard.db import get_db


def get_dashboard_metrics():
    db = get_db()
    total_submissions = db.execute("SELECT COUNT(*) AS count FROM submissions").fetchone()[
        "count"
    ]
    total_appeals = db.execute("SELECT COUNT(*) AS count FROM appeals").fetchone()["count"]
    average_confidence = db.execute(
        "SELECT AVG(confidence) AS average_confidence FROM submissions"
    ).fetchone()["average_confidence"]

    result_counts = {
        row["attribution"]: row["count"]
        for row in db.execute(
            """
            SELECT attribution, COUNT(*) AS count
            FROM submissions
            GROUP BY attribution
            ORDER BY attribution
            """
        ).fetchall()
    }
    content_type_counts = {
        row["content_type"]: row["count"]
        for row in db.execute(
            """
            SELECT content_type, COUNT(*) AS count
            FROM submissions
            GROUP BY content_type
            ORDER BY content_type
            """
        ).fetchall()
    }
    recent_submissions = [
        _submission_row_to_dict(row)
        for row in db.execute(
            """
            SELECT
                s.content_id,
                s.creator_id,
                s.title,
                s.content_type,
                s.attribution,
                s.confidence,
                s.ai_probability,
                s.status,
                s.created_at,
                s.metadata_json,
                c.certificate_id
            FROM submissions s
            LEFT JOIN certificates c
                ON c.creator_id = s.creator_id AND c.status = 'active'
            ORDER BY s.created_at DESC
            LIMIT 25
            """
        ).fetchall()
    ]
    recent_appeals = [
        dict(row)
        for row in db.execute(
            """
            SELECT appeal_id, content_id, creator_reasoning, status, created_at
            FROM appeals
            ORDER BY created_at DESC
            LIMIT 10
            """
        ).fetchall()
    ]

    appeal_rate = 0
    if total_submissions:
        appeal_rate = total_appeals / total_submissions

    return {
        "total_submissions": total_submissions,
        "total_appeals": total_appeals,
        "appeal_rate": round(appeal_rate, 4),
        "average_confidence": round(average_confidence or 0, 4),
        "result_counts": result_counts,
        "content_type_counts": content_type_counts,
        "recent_submissions": recent_submissions,
        "recent_appeals": recent_appeals,
    }


def _submission_row_to_dict(row):
    submission = dict(row)
    submission["metadata"] = json.loads(submission.pop("metadata_json") or "{}")
    if submission.get("certificate_id"):
        submission["verified_human_badge"] = build_verified_human_badge(
            submission["certificate_id"]
        )
    else:
        submission["verified_human_badge"] = None
    return submission
