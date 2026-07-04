"""
Thin wrapper around Tweepy for posting tweets and fetching engagement
metrics via the official Twitter/X API v2 — not cookie-based scraping.
Using the official API means this works within Twitter's terms of
service and is safe to hand to anyone, unlike session-cookie automation.

Requires a Twitter Developer App with OAuth 1.0a User Context credentials
(API key/secret + access token/secret) — free tier supports posting and
reading your own tweets' metrics.
"""
from __future__ import annotations


def make_client(api_key: str, api_secret: str, access_token: str, access_token_secret: str):
    import tweepy

    return tweepy.Client(
        consumer_key=api_key,
        consumer_secret=api_secret,
        access_token=access_token,
        access_token_secret=access_token_secret,
    )


def post_tweet(client, text: str) -> str:
    """Posts a tweet, returns its ID."""
    response = client.create_tweet(text=text)
    return response.data["id"]


def get_tweet_metrics(client, tweet_id: str) -> dict:
    """Returns public engagement metrics for a tweet: likes, retweets,
    replies, impressions (impression_count requires elevated access on
    some API tiers — missing keys default to 0 rather than erroring)."""
    import tweepy

    response = client.get_tweet(tweet_id, tweet_fields=["public_metrics"])
    if response.data is None:
        raise tweepy.errors.NotFound(f"tweet {tweet_id} not found (deleted?)")
    metrics = response.data.public_metrics or {}
    return {
        "likes": metrics.get("like_count", 0),
        "retweets": metrics.get("retweet_count", 0),
        "replies": metrics.get("reply_count", 0),
        "impressions": metrics.get("impression_count", 0),
    }
