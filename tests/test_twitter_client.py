import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from twitter_client import get_tweet_metrics, post_tweet


class _FakeTweetData:
    def __init__(self, id_, public_metrics=None):
        self.id = id_
        self.public_metrics = public_metrics


class _FakeResponse:
    def __init__(self, data):
        self.data = data


class _FakeTweepyClient:
    def __init__(self, create_tweet_result=None, get_tweet_result=None):
        self._create_tweet_result = create_tweet_result
        self._get_tweet_result = get_tweet_result

    def create_tweet(self, text):
        return self._create_tweet_result

    def get_tweet(self, tweet_id, tweet_fields=None):
        return self._get_tweet_result


def test_post_tweet_returns_id():
    fake_client = _FakeTweepyClient(
        create_tweet_result=_FakeResponse({"id": "12345"})
    )
    tweet_id = post_tweet(fake_client, "hello world")
    assert tweet_id == "12345"


def test_get_tweet_metrics_returns_defaults_for_missing_fields():
    fake_client = _FakeTweepyClient(
        get_tweet_result=_FakeResponse(_FakeTweetData("1", public_metrics={"like_count": 5}))
    )
    metrics = get_tweet_metrics(fake_client, "1")
    assert metrics == {"likes": 5, "retweets": 0, "replies": 0, "impressions": 0}


def test_get_tweet_metrics_raises_when_tweet_not_found(monkeypatch):
    fake_tweepy = types.ModuleType("tweepy")

    class _FakeNotFound(Exception):
        pass

    class _FakeErrors:
        NotFound = _FakeNotFound

    fake_tweepy.errors = _FakeErrors
    monkeypatch.setitem(sys.modules, "tweepy", fake_tweepy)

    fake_client = _FakeTweepyClient(get_tweet_result=_FakeResponse(None))
    try:
        get_tweet_metrics(fake_client, "does-not-exist")
        assert False, "expected NotFound"
    except _FakeNotFound:
        pass
