import json
import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_id TEXT NOT NULL,
            creator_id TEXT NOT NULL,
            attribution TEXT NOT NULL,
            confidence REAL NOT NULL,
            llm_score REAL NOT NULL,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS submissions (
            content_id TEXT PRIMARY KEY,
            creator_id TEXT NOT NULL,
            title TEXT NOT NULL,
            content_type TEXT NOT NULL DEFAULT 'text',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            attribution TEXT NOT NULL,
            confidence REAL NOT NULL,
            ai_probability REAL NOT NULL,
            label TEXT NOT NULL,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS appeals (
            appeal_id TEXT PRIMARY KEY,
            content_id TEXT NOT NULL,
            creator_reasoning TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (content_id) REFERENCES submissions (content_id)
        );

        CREATE TABLE IF NOT EXISTS verification_requests (
            request_id TEXT PRIMARY KEY,
            creator_id TEXT NOT NULL,
            verification_method TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            reviewed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS certificates (
            certificate_id TEXT PRIMARY KEY,
            creator_id TEXT NOT NULL,
            status TEXT NOT NULL,
            verification_method TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            reviewer_notes TEXT NOT NULL,
            issued_at TEXT NOT NULL,
            expires_at TEXT
        );
        """
    )
    _ensure_column(db, "submissions", "content_type", "TEXT NOT NULL DEFAULT 'text'")
    _ensure_column(db, "submissions", "metadata_json", "TEXT NOT NULL DEFAULT '{}'")
    db.commit()


def insert_submission(submission):
    get_db().execute(
        """
        INSERT INTO submissions (
            content_id, creator_id, title, content_type, metadata_json,
            attribution, confidence, ai_probability, label, status, payload,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            submission["content_id"],
            submission["creator_id"],
            submission["title"],
            submission.get("content_type", "text"),
            json.dumps(submission.get("metadata", {}), sort_keys=True),
            submission["attribution"],
            submission["confidence"],
            submission["ai_probability"],
            submission["label"],
            submission["status"],
            json.dumps(submission["payload"], sort_keys=True),
            submission["timestamp"],
            submission["timestamp"],
        ),
    )
    get_db().commit()


def get_submission(content_id):
    row = get_db().execute(
        "SELECT * FROM submissions WHERE content_id = ?", (content_id,)
    ).fetchone()
    if row is None:
        return None

    submission = dict(row)
    submission["payload"] = json.loads(submission["payload"])
    submission["metadata"] = json.loads(submission.get("metadata_json") or "{}")
    return submission


def update_submission_status(content_id, status, updated_at):
    get_db().execute(
        """
        UPDATE submissions
        SET status = ?, updated_at = ?
        WHERE content_id = ?
        """,
        (status, updated_at, content_id),
    )
    get_db().commit()


def insert_appeal(appeal):
    get_db().execute(
        """
        INSERT INTO appeals (
            appeal_id, content_id, creator_reasoning, status, created_at
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            appeal["appeal_id"],
            appeal["content_id"],
            appeal["creator_reasoning"],
            appeal["status"],
            appeal["timestamp"],
        ),
    )
    get_db().commit()


def insert_verification_request(record):
    get_db().execute(
        """
        INSERT INTO verification_requests (
            request_id, creator_id, verification_method, evidence_json,
            status, created_at, reviewed_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["request_id"],
            record["creator_id"],
            record["verification_method"],
            json.dumps(record.get("evidence", {}), sort_keys=True),
            record["status"],
            record["timestamp"],
            record.get("reviewed_at"),
        ),
    )
    get_db().commit()


def get_verification_request(request_id):
    row = get_db().execute(
        "SELECT * FROM verification_requests WHERE request_id = ?", (request_id,)
    ).fetchone()
    if row is None:
        return None

    record = dict(row)
    record["evidence"] = json.loads(record.get("evidence_json") or "{}")
    return record


def update_verification_request_status(request_id, status, reviewed_at):
    get_db().execute(
        """
        UPDATE verification_requests
        SET status = ?, reviewed_at = ?
        WHERE request_id = ?
        """,
        (status, reviewed_at, request_id),
    )
    get_db().commit()


def insert_certificate(record):
    get_db().execute(
        """
        INSERT OR REPLACE INTO certificates (
            certificate_id, creator_id, status, verification_method,
            evidence_json, reviewer_notes, issued_at, expires_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["certificate_id"],
            record["creator_id"],
            record["status"],
            record["verification_method"],
            json.dumps(record.get("evidence", {}), sort_keys=True),
            record.get("reviewer_notes", ""),
            record["issued_at"],
            record.get("expires_at"),
        ),
    )
    get_db().commit()


def get_active_certificate(creator_id):
    row = get_db().execute(
        """
        SELECT *
        FROM certificates
        WHERE creator_id = ? AND status = 'active'
        ORDER BY issued_at DESC
        LIMIT 1
        """,
        (creator_id,),
    ).fetchone()
    if row is None:
        return None

    record = dict(row)
    record["evidence"] = json.loads(record.get("evidence_json") or "{}")
    return record


def _ensure_column(db, table_name, column_name, column_definition):
    columns = {
        row["name"]
        for row in db.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in columns:
        db.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}")
