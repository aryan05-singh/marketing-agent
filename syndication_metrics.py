"""
Fetches tweet engagement metrics via Twitter/X's public syndication CDN
(cdn.syndication.twimg.com) — the same endpoint embed widgets use to render
like/reply counts on external sites. No API key, no developer app, no auth
of any kind.

Why this exists: X's official API has moved posting and metrics reads
behind paid tiers for many accounts (a free-tier app can get `401
Unauthorized` on `GET /2/tweets/:id` and `402 Payment Required` on
`POST /2/tweets`), even though the same numbers are publicly visible on
the tweet itself. This is a fallback path for exactly that situation —
use it via `--metrics-source syndication` when the official API is
unavailable or you don't want to set up a developer app at all.

Trade-off: retweet count and impression count are not exposed by this
endpoint (reported as 0). Likes and replies are — the two metrics most
useful for a feedback loop anyway.
"""
from __future__ import annotations

SYNDICATION_URL = "https://cdn.syndication.twimg.com/tweet-result"
_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def get_tweet_metrics(tweet_id: str) -> dict:
    """Returns public engagement metrics for a tweet: likes, retweets,
    replies, impressions. Retweets and impressions are always 0 (not
    exposed by this endpoint). Raises ValueError if the tweet isn't
    found (deleted, private, or too new for the syndication cache)."""
    import requests

    response = requests.get(
        SYNDICATION_URL,
        params={"id": tweet_id, "token": "a"},
        headers={"User-Agent": _USER_AGENT},
        timeout=15,
    )
    if response.status_code == 404:
        raise ValueError(f"tweet {tweet_id} not available via syndication (404)")
    response.raise_for_status()
    data = response.json()
    return {
        "likes": int(data.get("favorite_count") or 0),
        "retweets": 0,
        "replies": int(data.get("conversation_count") or 0),
        "impressions": 0,
    }
