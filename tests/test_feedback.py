import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from feedback import build_performance_notes
from history import record_metrics, record_post


def test_returns_none_with_no_history(tmp_path):
    assert build_performance_notes(tmp_path / "history.db") is None


def test_summarizes_top_posts(tmp_path):
    db = tmp_path / "history.db"
    record_post(db, "t1", "great post")
    record_metrics(db, "t1", {"likes": 42, "retweets": 3, "replies": 1, "impressions": 100})

    notes = build_performance_notes(db)
    assert "great post" in notes
    assert "42 likes" in notes
