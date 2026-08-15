import sqlite3
from contextlib import contextmanager

import config

_LANG_LIST = ", ".join(f"'{l}'" for l in config.LANGUAGES)
_FORMAT_LIST = ", ".join(f"'{f}'" for f in config.FORMATS)

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    language TEXT NOT NULL CHECK (language IN ({_LANG_LIST})),
    format TEXT NOT NULL CHECK (format IN ({_FORMAT_LIST})),
    source TEXT NOT NULL DEFAULT 'page_style' CHECK (source IN ('page_style', 'trending')),
    topic TEXT,
    image_suggestion TEXT,
    needs_review INTEGER NOT NULL DEFAULT 0 CHECK (needs_review IN (0, 1)),
    needs_review_reason TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'posted')),
    fb_post_id TEXT,
    batch_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    posted_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_drafts_status ON drafts(status);
CREATE INDEX IF NOT EXISTS idx_drafts_created_at ON drafts(created_at);

CREATE TABLE IF NOT EXISTS source_posts (
    fb_post_id TEXT PRIMARY KEY,
    message TEXT,
    created_time TEXT,
    likes INTEGER NOT NULL DEFAULT 0,
    comments INTEGER NOT NULL DEFAULT 0,
    shares INTEGER NOT NULL DEFAULT 0,
    fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@contextmanager
def _connect():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def _row_to_draft(row):
    d = dict(row)
    d["needs_review"] = bool(d["needs_review"])
    return d


def insert_draft(
    text,
    language,
    format,
    topic,
    image_suggestion,
    needs_review,
    needs_review_reason,
    source="page_style",
    batch_id=None,
):
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO drafts
               (text, language, format, source, topic, image_suggestion,
                needs_review, needs_review_reason, batch_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                text,
                language,
                format,
                source,
                topic,
                image_suggestion,
                1 if needs_review else 0,
                needs_review_reason,
                batch_id,
            ),
        )
        return cur.lastrowid


def get_drafts(status=None):
    with _connect() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM drafts WHERE status = ? ORDER BY created_at ASC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM drafts ORDER BY created_at ASC"
            ).fetchall()
        return [_row_to_draft(r) for r in rows]


def get_draft(draft_id):
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM drafts WHERE id = ?", (draft_id,)
        ).fetchone()
        return _row_to_draft(row) if row else None


def count_pending():
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM drafts WHERE status = 'pending'"
        ).fetchone()
        return row["n"]


def update_draft_text(draft_id, text):
    with _connect() as conn:
        conn.execute(
            "UPDATE drafts SET text = ?, updated_at = datetime('now') WHERE id = ?",
            (text, draft_id),
        )


def update_draft_status(draft_id, status, fb_post_id=None, posted_at=None):
    with _connect() as conn:
        conn.execute(
            """UPDATE drafts
               SET status = ?, fb_post_id = ?, posted_at = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (status, fb_post_id, posted_at, draft_id),
        )


def update_draft_content(
    draft_id, text, topic, image_suggestion, needs_review, needs_review_reason
):
    with _connect() as conn:
        conn.execute(
            """UPDATE drafts
               SET text = ?, topic = ?, image_suggestion = ?,
                   needs_review = ?, needs_review_reason = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (
                text,
                topic,
                image_suggestion,
                1 if needs_review else 0,
                needs_review_reason,
                draft_id,
            ),
        )


def upsert_source_posts(posts):
    with _connect() as conn:
        conn.executemany(
            """INSERT INTO source_posts (fb_post_id, message, created_time, likes, comments, shares)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(fb_post_id) DO UPDATE SET
                   message=excluded.message,
                   created_time=excluded.created_time,
                   likes=excluded.likes,
                   comments=excluded.comments,
                   shares=excluded.shares,
                   fetched_at=datetime('now')""",
            [
                (
                    p["id"],
                    p.get("message", ""),
                    p.get("created_time", ""),
                    p.get("likes", 0),
                    p.get("comments", 0),
                    p.get("shares", 0),
                )
                for p in posts
            ],
        )


def get_source_posts():
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM source_posts ORDER BY likes + comments * 2 + shares * 3 DESC"
        ).fetchall()
        return [dict(r) for r in rows]
