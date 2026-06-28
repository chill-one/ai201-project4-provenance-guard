import sqlite3
import json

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
        """
    )
    db.commit()


def insert_submission(submission):
    get_db().execute(
        """
        INSERT INTO submissions (
            content_id, creator_id, title, attribution, confidence,
            ai_probability, label, status, payload, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            submission["content_id"],
            submission["creator_id"],
            submission["title"],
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
