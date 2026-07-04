"""
Turns past post performance into a short, plain-text summary that
content_generator.py feeds back into the next generation call — this is
the "learn from what worked" loop, not just a one-shot content generator.

Kept as simple, deterministic summarization (no LLM call needed here) —
just ranks and formats. The *interpretation* of why something worked is
left to the content-generation model itself, which sees the raw examples.
"""
from __future__ import annotations

from pathlib import Path

from history import get_top_posts


def build_performance_notes(db_path: Path, limit: int = 5) -> str | None:
    top_posts = get_top_posts(db_path, limit=limit)
    if not top_posts:
        return None

    lines = []
    for post in top_posts:
        lines.append(
            f'- "{post["text"]}" → {post["likes"]} likes, {post["retweets"]} retweets, '
            f'{post["replies"]} replies'
        )
    return "\n".join(lines)
