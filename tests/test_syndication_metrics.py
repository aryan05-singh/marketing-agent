import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from syndication_metrics import get_tweet_metrics


class _FakeResponse:
    def __init__(self, status_code, json_data=None):
        self.status_code = status_code
        self._json_data = json_data or {}

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")


def _install_fake_requests(monkeypatch, response):
    fake_requests = types.ModuleType("requests")
    fake_requests.get = lambda *args, **kwargs: response
    monkeypatch.setitem(sys.modules, "requests", fake_requests)


def test_get_tweet_metrics_returns_likes_and_replies(monkeypatch):
    _install_fake_requests(
        monkeypatch,
        _FakeResponse(200, {"favorite_count": 12, "conversation_count": 3}),
    )
    metrics = get_tweet_metrics("123")
    assert metrics == {"likes": 12, "retweets": 0, "replies": 3, "impressions": 0}


def test_get_tweet_metrics_defaults_missing_fields_to_zero(monkeypatch):
    _install_fake_requests(monkeypatch, _FakeResponse(200, {}))
    metrics = get_tweet_metrics("123")
    assert metrics == {"likes": 0, "retweets": 0, "replies": 0, "impressions": 0}


def test_get_tweet_metrics_raises_on_404(monkeypatch):
    _install_fake_requests(monkeypatch, _FakeResponse(404))
    try:
        get_tweet_metrics("does-not-exist")
        assert False, "expected ValueError"
    except ValueError:
        pass
