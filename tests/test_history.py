import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from history import get_posts_without_metrics, get_top_posts, record_metrics, record_post


def test_record_and_retrieve_post(tmp_path):
    db = tmp_path / "history.db"
    record_post(db, "tweet-1", "hello world", posted_at=time.time())

    pending = get_posts_without_metrics(db, min_age_hours=0)
    assert len(pending) == 1
    assert pending[0]["tweet_id"] == "tweet-1"


def test_posts_too_recent_are_not_pending(tmp_path):
    db = tmp_path / "history.db"
    record_post(db, "tweet-1", "hello world", posted_at=time.time())

    pending = get_posts_without_metrics(db, min_age_hours=24)
    assert pending == []


def test_record_metrics_updates_post(tmp_path):
    db = tmp_path / "history.db"
    record_post(db, "tweet-1", "hello world", posted_at=time.time() - 100)
    record_metrics(db, "tweet-1", {"likes": 10, "retweets": 2, "replies": 1, "impressions": 500})

    pending = get_posts_without_metrics(db, min_age_hours=0)
    assert pending == []  # metrics now collected, no longer pending

    top = get_top_posts(db)
    assert top[0]["likes"] == 10


def test_top_posts_ranked_by_likes(tmp_path):
    db = tmp_path / "history.db"
    record_post(db, "low", "meh tweet")
    record_post(db, "high", "great tweet")
    record_metrics(db, "low", {"likes": 2, "retweets": 0, "replies": 0, "impressions": 10})
    record_metrics(db, "high", {"likes": 99, "retweets": 5, "replies": 3, "impressions": 1000})

    top = get_top_posts(db, limit=2)
    assert top[0]["text"] == "great tweet"
    assert top[1]["text"] == "meh tweet"


def test_missing_db_returns_empty(tmp_path):
    assert get_posts_without_metrics(tmp_path / "missing.db") == []
    assert get_top_posts(tmp_path / "missing.db") == []
