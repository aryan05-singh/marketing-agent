"""
Persists every generated and posted tweet to SQLite, along with engagement
metrics once collected. This is what powers the feedback loop — without a
record of what was posted and how it performed, there's nothing for
feedback.py to learn from.
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tweet_id TEXT UNIQUE,
            text TEXT NOT NULL,
            posted_at REAL NOT NULL,
            likes INTEGER,
            retweets INTEGER,
            replies INTEGER,
            impressions INTEGER,
            metrics_collected_at REAL
        )
        """
    )
    return conn


def record_post(db_path: Path, tweet_id: str, text: str, posted_at: float | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO posts (tweet_id, text, posted_at) VALUES (?, ?, ?)",
            (tweet_id, text, posted_at if posted_at is not None else time.time()),
        )
        conn.commit()
    finally:
        conn.close()


def record_metrics(db_path: Path, tweet_id: str, metrics: dict) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            """
            UPDATE posts
            SET likes = ?, retweets = ?, replies = ?, impressions = ?, metrics_collected_at = ?
            WHERE tweet_id = ?
            """,
            (
                metrics["likes"],
                metrics["retweets"],
                metrics["replies"],
                metrics["impressions"],
                time.time(),
                tweet_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_posts_without_metrics(db_path: Path, min_age_hours: float = 1.0) -> list[dict]:
    """Posts old enough that engagement has had time to accumulate, but
    metrics haven't been collected yet (or are due for a refresh)."""
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    try:
        cutoff = time.time() - min_age_hours * 3600
        rows = conn.execute(
            "SELECT tweet_id, text, posted_at FROM posts "
            "WHERE posted_at <= ? AND metrics_collected_at IS NULL",
            (cutoff,),
        ).fetchall()
    finally:
        conn.close()
    return [{"tweet_id": r[0], "text": r[1], "posted_at": r[2]} for r in rows]


def get_top_posts(db_path: Path, limit: int = 5) -> list[dict]:
    """Best-performing posts by like count, for feedback.py to summarize."""
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            """
            SELECT text, likes, retweets, replies, impressions FROM posts
            WHERE metrics_collected_at IS NOT NULL
            ORDER BY likes DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    finally:
        conn.close()
    return [
        {"text": r[0], "likes": r[1], "retweets": r[2], "replies": r[3], "impressions": r[4]} for r in rows
    ]
