#!/usr/bin/env python3
"""
marketing-agent — an autonomous content-generation-to-posting-to-learning
loop for Twitter/X, built the same way as linux-guardian: config-driven,
deterministic where possible, AI only where genuine judgment/creativity is
needed, and safe-by-default (dry-run unless you explicitly opt in to
posting).

The loop:
    generate (AI, grounded in past performance) -> post (deterministic,
    rate-limited) -> collect-metrics (deterministic) -> feedback (folds
    back into the next generate call)

Usage:
    python3 agent.py --config config.yaml --generate --dry-run
    python3 agent.py --config config.yaml --generate --post
    python3 agent.py --config config.yaml --collect-metrics
    python3 agent.py --config config.yaml --top-posts
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from content_generator import generate_tweets  # noqa: E402
from feedback import build_performance_notes  # noqa: E402
from history import get_posts_without_metrics, get_top_posts, record_metrics, record_post  # noqa: E402
from syndication_metrics import get_tweet_metrics as get_tweet_metrics_syndication  # noqa: E402
from twitter_client import get_tweet_metrics, make_client, post_tweet  # noqa: E402

_ENV_VAR_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _interpolate_env(value):
    if isinstance(value, str):
        def replace(match: "re.Match[str]") -> str:
            var_name = match.group(1)
            if var_name not in os.environ:
                raise KeyError(f"environment variable {var_name!r} referenced in config but not set")
            return os.environ[var_name]

        return _ENV_VAR_PATTERN.sub(replace, value)
    if isinstance(value, dict):
        return {k: _interpolate_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_interpolate_env(v) for v in value]
    return value


def load_config(config_path: Path) -> dict:
    raw = yaml.safe_load(config_path.read_text()) or {}
    return _interpolate_env(raw)


def cmd_generate(config: dict, db_path: Path, do_post: bool) -> None:
    business = config["business"]
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ANTHROPIC_API_KEY is required to generate content")
        sys.exit(1)

    notes = build_performance_notes(db_path)
    if notes:
        print(f"Using performance notes from {notes.count(chr(10)) + 1} past posts.")

    tweets = generate_tweets(
        business_description=business["description"],
        audience=business["audience"],
        tone=business.get("tone", "casual, direct"),
        count=config.get("posts_per_run", 3),
        api_key=api_key,
        model=config.get("model", "claude-sonnet-5"),
        past_performance_notes=notes,
    )

    print(f"Generated {len(tweets)} tweets:\n")
    for i, tweet in enumerate(tweets, 1):
        print(f"{i}. {tweet}\n")

    if not do_post:
        print("(dry run — nothing posted. Pass --post to actually publish.)")
        return

    twitter_cfg = config["twitter"]
    client = make_client(
        api_key=twitter_cfg["api_key"],
        api_secret=twitter_cfg["api_secret"],
        access_token=twitter_cfg["access_token"],
        access_token_secret=twitter_cfg["access_token_secret"],
    )

    delay_seconds = config.get("post_delay_seconds", 30)
    for i, tweet in enumerate(tweets):
        if i > 0:
            time.sleep(delay_seconds)
        try:
            tweet_id = post_tweet(client, tweet)
            record_post(db_path, tweet_id, tweet)
            print(f"Posted: {tweet_id}")
        except Exception as e:
            print(f"FAILED to post tweet {i + 1}: {e}")
            print("Stopping — not attempting remaining tweets in this batch.")
            break


def cmd_collect_metrics(config: dict, db_path: Path, min_age_hours: float, metrics_source: str) -> None:
    if metrics_source == "syndication":
        # No credentials needed — public CDN endpoint. Use this when the
        # official API is unavailable (free-tier lockout) or you'd rather
        # skip developer-app setup. Retweets/impressions come back as 0.
        fetch = get_tweet_metrics_syndication
    else:
        twitter_cfg = config["twitter"]
        client = make_client(
            api_key=twitter_cfg["api_key"],
            api_secret=twitter_cfg["api_secret"],
            access_token=twitter_cfg["access_token"],
            access_token_secret=twitter_cfg["access_token_secret"],
        )
        fetch = lambda tweet_id: get_tweet_metrics(client, tweet_id)  # noqa: E731

    pending = get_posts_without_metrics(db_path, min_age_hours=min_age_hours)
    if not pending:
        print("No posts due for metrics collection.")
        return

    for post in pending:
        try:
            metrics = fetch(post["tweet_id"])
            record_metrics(db_path, post["tweet_id"], metrics)
            print(f"{post['tweet_id']}: {metrics}")
        except Exception as e:
            print(f"Could not fetch metrics for {post['tweet_id']}: {e}")


def cmd_top_posts(db_path: Path, limit: int) -> None:
    top = get_top_posts(db_path, limit=limit)
    if not top:
        print("No post performance data yet.")
        return
    for post in top:
        print(f"{post['likes']} likes | {post['retweets']} RT | {post['replies']} replies — {post['text']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="marketing-agent: generate -> post -> learn loop")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--generate", action="store_true", help="Generate a new batch of tweets")
    parser.add_argument(
        "--post", action="store_true", help="Actually publish (with --generate); default is dry-run"
    )
    parser.add_argument(
        "--collect-metrics", action="store_true", help="Fetch engagement metrics for past posts"
    )
    parser.add_argument(
        "--min-age-hours", type=float, default=1.0, help="Minimum post age before collecting metrics"
    )
    parser.add_argument(
        "--metrics-source",
        choices=["api", "syndication"],
        default=None,
        help=(
            "Where --collect-metrics reads engagement from. 'api' (default) uses the "
            "official Twitter/X API via your configured credentials. 'syndication' uses "
            "the public syndication CDN instead — no credentials needed, but only likes "
            "and replies are available (retweets/impressions report as 0). Use this if "
            "your account's API tier can't read metrics (e.g. a 401/402 from the official "
            "API). Overrides the 'metrics_source' config key if both are set."
        ),
    )
    parser.add_argument("--top-posts", action="store_true", help="Show best-performing posts so far")
    parser.add_argument("--limit", type=int, default=5, help="How many posts to show for --top-posts")
    args = parser.parse_args()

    config = load_config(args.config)
    db_path = Path(config.get("history_db", "marketing_agent.db"))

    if args.generate:
        cmd_generate(config, db_path, do_post=args.post)
    elif args.collect_metrics:
        metrics_source = args.metrics_source or config.get("metrics_source", "api")
        cmd_collect_metrics(config, db_path, min_age_hours=args.min_age_hours, metrics_source=metrics_source)
    elif args.top_posts:
        cmd_top_posts(db_path, limit=args.limit)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
