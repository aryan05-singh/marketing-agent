"""
AI content generation for the marketing agent.

Given a business description, target audience, and tone, asks Claude to
generate a batch of distinct tweet drafts. If past performance data is
available (from feedback.py), it's included as context so the model can
lean into what has actually worked rather than generating in a vacuum
every time — this is the "learning loop" part of the agent.

Kept deliberately simple: one Claude call per batch, structured output
(JSON array of tweet texts) parsed directly. No tool-use loop here —
content generation doesn't need external evidence gathering the way
root-cause investigation does (see linux-guardian's ai_investigate.py for
that pattern); it needs creative generation grounded in the business
context you give it.
"""
from __future__ import annotations

import json


SYSTEM_PROMPT = """You are a social media copywriter generating tweets for \
a business. You will be given a business description, target audience, \
tone, and optionally notes on what has performed well in past posts.

Generate distinct, non-repetitive tweet drafts. Each must:
- Be under 280 characters
- Sound like a real person, not corporate marketing-speak
- Have a clear angle (a specific insight, story, or hook) — never generic \
"check out our product" filler
- Avoid fabricated statistics or claims not grounded in the business \
description you were given

Respond with ONLY a JSON array of strings, one per tweet, no other text. \
Example: ["tweet one text", "tweet two text"]"""


def generate_tweets(
    business_description: str,
    audience: str,
    tone: str,
    count: int,
    api_key: str,
    model: str = "claude-sonnet-5",
    past_performance_notes: str | None = None,
) -> list[str]:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)

    user_content = (
        f"Business: {business_description}\n"
        f"Target audience: {audience}\n"
        f"Tone: {tone}\n"
        f"Generate {count} tweet drafts."
    )
    if past_performance_notes:
        user_content += f"\n\nWhat's worked in past posts (lean into this):\n{past_performance_notes}"

    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    text = "".join(block.text for block in response.content if block.type == "text")
    tweets = json.loads(text)

    if not isinstance(tweets, list) or not all(isinstance(t, str) for t in tweets):
        raise ValueError(f"expected a JSON array of strings, got: {text!r}")

    return tweets
